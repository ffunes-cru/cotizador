# Recetas

Cambios habituales de código, paso a paso. Al terminar cualquier cambio: tests, regenerar
[la referencia](referencia.md) (comando en [Herramientas](herramientas.md#comandos-frecuentes)), actualizar el
documento de `docs/` que corresponda y commitear todo junto.

Los cambios que no requieren programar (cargar o corregir la matriz, planes de pago, ajustes, códigos de
Teamcenter) están en [Administración](administracion/index.md). Agregar un accesorio a mano está en
[Corregir la matriz a mano](administracion/matriz-corregir.md#agregar-un-accesorio-a-mano).

## Agregar una columna al importador

1. `FIXED_COLUMNS` en [`models/sembradora_import_wizard.py`](../models/sembradora_import_wizard.py).
2. Leerla en `_parse()` (con su validación y mensaje con `where`).
3. Escribirla en el `_import_*` que corresponda.
4. Test en [`tests/test_importer.py`](../tests/test_importer.py) (caso válido y error).
5. Documentarla en [importador.md](importador.md) (§2 y, si tiene errores nuevos, §10).

## Agregar un ajuste

1. Campo en [`models/res_config_settings.py`](../models/res_config_settings.py): con `config_parameter='cotizador.<nombre>'` (parámetro) o
   `related='company_id.<campo>'` (si depende de la compañía; el campo va en `res_company.py`).
2. Mostrarlo en [`views/res_config_settings_view.xml`](../views/res_config_settings_view.xml).
3. Leerlo donde se usa: `env['ir.config_parameter'].sudo().get_param('cotizador.<nombre>', <defecto>)` o
   `company.<campo>`.
4. Documentarlo en [Cambiar los ajustes](administracion/ajustes.md) y su parámetro en
   [Operación técnica](operacion.md#parámetros-del-sistema).

## Agregar una sección o un tipo de línea a la cotización

1. Valor nuevo en `cotizador_section` (`sale.order.line`, [`models/sale_order_inherit.py`](../models/sale_order_inherit.py)). Las secciones se
   identifican siempre por este campo, nunca por el texto.
2. Si la línea tiene que tratarse aparte en los totales, una marca booleana (como `is_descuento`) y su lugar
   en `_compute_totales_cotizador()`.
3. Si no tiene producto, sumarla a `_confirmation_error_message()`.
4. Mostrarla en [`report/report_cotizacion_planes.xml`](../report/report_cotizacion_planes.xml) y [`views/portal_templates.xml`](../views/portal_templates.xml).

## Cambiar una regla de accesorios

Las reglas viven en tres lugares que tienen que decir lo mismo (ver [Flujos](flujos.md#reglas-de-accesorios)):

1. `validate_rule_set()` ([`models/sembradora_config.py`](../models/sembradora_config.py)): coherencia del estándar; la usan la restricción y el importador.
2. `_check_accessory_selection()` (mismo archivo): validación de una selección al confirmar, y de las líneas de la
   cotización al guardarla (`sale.order._cotizador_check_configuraciones()`).
3. `_evaluateAccessoryRules()` / `selectChoice()` ([`static/src/components/configurador/configurador.js`](../static/src/components/configurador/configurador.js)): guía en el navegador.

Editar una línea suelta también revalida su configuración (`_check_config_rules` en la línea).

Tests en [`tests/test_importer.py`](../tests/test_importer.py) (`test_rule_coherence_errors`), [`tests/test_configurator.py`](../tests/test_configurator.py)
(`test_choice_option_in_exclusion_group`) y el tour `cotizador_configurator_tour`.

## Cambiar cómo se calcula un precio

Todo pasa por `_price_compute` ([`models/product_template_inherit.py`](../models/product_template_inherit.py)) y la lista de precios. No calcular
precios en el JavaScript ni en el controller: el servidor los recalcula al confirmar. Tests en
[`tests/test_configurator.py`](../tests/test_configurator.py) (`test_pricelist_applies_to_machine_and_accessories`,
`test_product_currency_and_tax_setting`, `test_quotation_pricelist_applied_when_configuring`).

## Documentar código

El código se documenta en español, con las etiquetas `@file`, `@param` y `@return`. [`tests/test_documentacion.py`](../tests/test_documentacion.py) falla si falta
algo (lo verifica [`tools/documentacion.py`](../tools/documentacion.py), que también dice exactamente qué falta).

**Python**: el archivo empieza con un docstring `@file`; cada clase y función tiene docstring; cada
parámetro, `@param`; si devuelve algo, `@return`; las excepciones que el usuario puede ver, `@throws`.
Las constantes de módulo llevan un comentario `##` arriba. Un ejemplo completo:
[models/config_sheet.py](../models/config_sheet.py).

**JavaScript**: el archivo empieza con un bloque `/** @file ... */`; cada clase, método y función tiene un
bloque `/** ... */` inmediatamente arriba, con `@param nombre` por parámetro y `@returns` si devuelve algo. Un
ejemplo completo: [configurador.js](../static/src/components/configurador/configurador.js).

Qué escribir: **qué hace y por qué**, no cómo (eso lo dice el código). Mencionar quién lo llama si no es
obvio, las unidades y monedas de los importes, y las reglas de negocio que aplica.

El sitio de documentación muestra cada docstring en la página de código de su archivo, junto al grafo de
llamadas de la función (ver [Herramientas](herramientas.md#sitio-de-documentación-sphinx)).

## Actualizar la documentación

La documentación está separada por lector: la **guía de uso** (`docs/uso/`) para el vendedor, la
**administración** (`docs/administracion/`, más `importador.md`) para quien configura, y **desarrollo** (el resto
de `docs/`). Las dos primeras son tutoriales: una tarea por página, con los nombres que se ven en pantalla y sin
código. Desarrollo explica el diseño y enlaza al código en vez de copiarlo. Un cambio visible para el usuario va
en su tutorial y, si cambia el diseño, en desarrollo.

| Cambió… | Actualizar |
|---|---|
| Un modelo, campo, permiso o método público | Regenerar `docs/referencia.md`. |
| El formato del CSV o un error del importador | `docs/importador.md`. |
| Un ajuste | `docs/administracion/ajustes.md` y su parámetro en `docs/operacion.md`. |
| Un menú o una pantalla del administrador | El tutorial de `docs/administracion/` que corresponda. |
| Algo que ve o hace el vendedor (botón, asistente, total) | El tutorial de `docs/uso/` que corresponda. |
| La tienda o el portal del cliente | `docs/uso/tienda.md` y `docs/administracion/tienda.md`. |
| Un estado, una regla o un flujo | `docs/flujos.md`. |
| Un grupo, permiso o protección | `docs/seguridad.md` y, si cambia quién hace qué, `docs/uso/niveles.md`. |
| Se resolvió o apareció un problema conocido | `docs/pendientes.md`. |
| Un documento nuevo | Agregarlo al `toctree` de `docs/index.md`. |

Todo botón, menú o campo que un tutorial nombra en negrita tiene que existir con ese texto en las vistas.

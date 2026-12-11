# Mantenibilidad

Estado del código medido con **complejidad ciclomática** función por función, con los puntos críticos
analizados y una lista priorizada de mejoras. La primera parte se escribe a mano; desde
*Resumen por área* el documento lo genera `tools/complejidad.py`.

## Qué se mide

### Complejidad ciclomática (CCN)

Es la cantidad de **caminos independientes** que tiene una función: 1 más uno por cada punto en que el
código se bifurca. Se usa porque se relaciona directamente con dos costos:

- **Entender**: cada bifurcación es un caso más que hay que tener en la cabeza al leer o cambiar la
  función.
- **Probar**: es la cantidad mínima de tests para recorrer todos los caminos. Una función con CCN 40
  necesita 40 casos para cubrirse entera; en la práctica, nadie los escribe.

La mide [lizard](https://github.com/terryyin/lizard) 1.25, igual para Python y JavaScript. Suma 1 por:

| Python | JavaScript |
|---|---|
| `if`, `elif`, `for`, `while`, `except`, `finally` | `if`, `for`, `while`, `catch`, `case` |
| `and`, `or` (también dentro de f-strings) | `&&`, `\|\|`, `??` (también dentro de `` `${…}` ``) |
| `if` y `for` de una comprensión; `x if c else y` | el ternario `c ? x : y` |

No suman: `else`, `with`, `return`, ni el encadenamiento opcional `?.` de JavaScript.

### Escala

| Rango | CCN | Lectura |
|:-:|--:|---|
| **A** | 1–5 | Simple. Se entiende de una lectura. |
| **B** | 6–10 | Bien estructurada. Es el techo para código nuevo. |
| **C** | 11–20 | Compleja. Aceptable si la complejidad es del problema (muchas validaciones), no de la forma. |
| **D** | 21–30 | Muy compleja. Cuesta cambiarla sin romper un caso; conviene dividirla. |
| **E** | 31–40 | Alarmante. |
| **F** | 41+ | Inmantenible en la práctica: nadie puede tener todos los caminos en la cabeza ni probarlos. |

Es la escala de McCabe que usan radon y SonarQube. Además se mide:

- **Líneas de código** (NLOC): líneas con código, sin comentarios ni líneas en blanco. Más de ~60 en una
  función suele indicar que hace varias cosas.
- **Parámetros**: más de 5 suele indicar que falta agrupar datos (un dict o un registro).

### Lo que la cifra no dice

- **Inflación por valores por defecto.** `x or ''` suma 1 aunque no sea una decisión de negocio. Por
  ejemplo, `plan_pago._compute_name` da 18, pero tiene 5 caminos reales; los otros 13 son `or ''` dentro
  de f-strings.
- **Funciones largas pero lineales.** Una función que arma HTML puede tener CCN bajo y 150 líneas: hay
  que mirar también las líneas de código.
- **Funciones anónimas.** En JavaScript cada callback (`forEach(x => …)`) se mide aparte de la función
  que lo contiene. La función que lo contiene "parece" más simple de lo que es.
- **No mide anidamiento ni nombres.** Dos funciones con el mismo CCN pueden leerse muy distinto.

## Estado general

**Saludable, con la deuda concentrada.** De 421 funciones, el 94 % está en A o B y la mediana es 2. Hay
10 funciones en D o F, en 7 archivos, y 16 en C. Todas las demás se entienden de una lectura.

Lo más importante: **el núcleo de precios y totales está en A–B**. Es el código cuyo error cuesta plata y
el que más se toca. Además, los tests lo recorren casi entero:

| Función | Qué hace | CCN | Cobertura |
|---|---|--:|--:|
| `product.template._price_compute` | Precio de matriz convertido a la moneda de la lista | 4 | 100 % |
| `sale.order._compute_totales_cotizador` | Cascada de totales | 2 | 100 % |
| `sale.order._cotizador_update_adjustments` | Recalcula descuentos y plan sobre el neto | 10 | 100 % |
| `sale.order._cotizador_tax_groups` | Base de cada grupo de impuestos | 5 | 100 % |
| `sale.order.line._compute_price_unit` | No pisa el precio de las líneas especiales | 3 | 100 % |
| `sembradora.config.rel._get_accessory_offer` | Accesorios y precios de una configuración | 8 | 94 % |
| `sembradora.config.rel._get_variant` | Variante de una configuración | 3 | 77 % |
| `product.template._filter_combinations_impossible_by_config` | Una variante por configuración | 8 | 100 % |

*Cobertura*: porcentaje de las líneas de la función que ejecutan los tests del módulo (`coverage.py`,
noviembre de 2026). En total, los tests recorren el 86 % de las líneas de Python del servidor. El
JavaScript no se mide; lo prueban los dos tours.

La complejidad alta está en los **bordes**: leer archivos (importador, Teamcenter), dibujar pantallas
(configurador de la tienda, asistentes) y validar el formulario público. Ahí un error se ve enseguida (un
mensaje, una pantalla que no dibuja), no es un importe equivocado en silencio.

### El riesgo real: complejo y sin tests

Una función compleja con tests se puede cambiar: si se rompe un caso, un test avisa. Una compleja
**sin** tests es donde un cambio rompe algo sin que nadie se entere. Cruzando las dos medidas (funciones C
o peor del servidor):

| Función | CCN | Cobertura | Qué hace |
|---|--:|--:|---|
| `sale.order.action_ver_bcra_wizard` | 11 | 6 % | Informe BCRA |
| `cotizador.plan.pago.template.line._compute_name` | 18 | 9 % | Nombre de una opción de plan |
| `cotizador.plan.pago.template.line.action_select_line` | 26 | 65 % | Agregar un plan a la cotización |

Las tres son de bajo riesgo: el informe BCRA solo muestra datos y las dos del plan de pago se reordenan
con la mejora 1 de la lista de abajo.

El hueco más grande eran el **Studio** (27 % de cobertura) y el **Asistente de Precios** (39 %), que
escribían la matriz y los precios casi sin tests. Eran pruebas de concepto: se sacaron de `dev` y `main`
(la matriz se edita con el importador CSV) y quedan archivados en la rama `poc/studio-precios`. Con ellos
se fueron unas 3.900 líneas.

Teamcenter estaba en esta tabla (plantilla 2 %, lectura del archivo 53 %) hasta que se escribió
`tests/test_teamcenter.py`: plantilla en Excel y CSV, ida y vuelta con Ingeniería, archivos parciales e
ids cruzados. El archivo pasó de 58 % a 87 %, y los tests encontraron un error: los mensajes de
`action_generate_template` fallaban con `UnboundLocalError` porque un bucle usaba `_` como variable.

## Puntos críticos

Las 10 funciones en rango D o F, de mayor a menor. Para cada una: por qué es compleja, qué riesgo tiene y
cómo bajarla. La cobertura es la de los tests del módulo (`tests/`) medida con `coverage.py`.

### F · `engineering.code.wizard.action_analyze_file` — CCN 57, 192 líneas

[models/engineering_code_wizard.py](../models/engineering_code_wizard.py#L271) · Teamcenter, paso 2.

**Por qué.** Hace cinco cosas en una función: arma los mapas de búsqueda (variantes y configuraciones por
id y por tupla de valores), detecta la columna del código y las de atributos, cruza cada fila (primero
por `ID_Odoo`, después por valores con la tabla de alias) y arma el informe HTML con f-strings. Solo el
informe suma ~10 caminos.

**Riesgo.** Medio. El cruce es la parte delicada: un cruce equivocado escribe el código de Teamcenter en
la variante que no es. El HTML interpola valores del archivo sin escapar; hoy los limpia el sanitizador
del campo `preview_html`, pero depende de él. La tabla de alias está en [Pendientes](pendientes.md) #1.
Cobertura: 90 %.

**Propuesta.** Dividir en `_lookup_maps()`, `_detect_columns(first_row)` y `_match_row(row, maps)`.
Pasar el informe a una plantilla QWeb (`ir.qweb._render`), que escapa sola. Cuando vuelva la plantilla
de Ingeniería y se quite la tabla de alias (Pendientes #1), `_match_row` queda en ~5. El cálculo de
`total_variants` por producto cartesiano de valores es del diseño anterior (variantes dinámicas) y se puede
borrar: hoy una máquina con configuraciones siempre tiene sus variantes.

### F · `render` (configurador de la tienda) — CCN 43, 182 líneas

[static/src/js/cotizador_sequential_configurator.js](../static/src/js/cotizador_sequential_configurator.js#L224)

**Por qué.** Redibuja todo el configurador paso a paso en una función: estados vacíos, barra de
progreso, chips de lo elegido, botón anterior, resumen final o paso activo (con el rango de precios de
cada opción), próximos pasos y habilitación de los botones. Unos 20 de los 43 caminos son
`if (this.elemento)`: verificar que cada nodo exista antes de tocarlo.

**Riesgo.** Bajo para los datos (el servidor revalida la configuración), alto para el mantenimiento:
cualquier cambio visual de la ficha pasa por esta función. El tour `cotizador_website_quote_tour` cubre el
camino feliz.

**Propuesta.** Dividir en `renderProgress()`, `renderChips()`, `renderSummary(config)`,
`renderStep()`, `renderUpcoming()` y `setQuoteEnabled(bool)`. Reemplazar los `if (this.x)` por
`this.x?.…` o exigir los nodos una vez en `setup()`. Mover el HTML a plantillas QWeb
(`renderToElement`). Resultado esperado: ninguna parte arriba de 8.

### F · `sembradora.import.wizard._parse` — CCN 42, 104 líneas

[models/sembradora_import_wizard.py](../models/sembradora_import_wizard.py#L183) · Importador.

**Por qué.** Valida encabezados y después recorre las filas tratando los tres tipos (BASE, OPCIONAL,
ESTANDAR) y las reglas en el mismo bucle. Cada validación es un camino. **Buena parte de la complejidad es
del problema**: el importador tiene que rechazar con un mensaje claro cada error posible del CSV.

**Riesgo.** Bajo: `tests/test_importer.py` la recorre en un 83 % y la función no escribe nada; un error se
ve en el análisis antes de importar.

**Propuesta.** Separar `_parse_header()`, `_parse_base_row()`, `_parse_accessory_row()` y
`_parse_rules(where, texto)`. La suma de caminos no baja, pero cada parte queda en B–C y se puede probar
sola. Prioridad baja.

### D · `cotizador.plan.pago.template.line.action_select_line` — CCN 26, 56 líneas

[models/plan_pago.py](../models/plan_pago.py#L101) · Plan de pago.

**Por qué.** Busca la cotización en tres lugares del contexto y arma la descripción con un `if/elif` por
tipo de plan, campo por campo con `or '-'` (la mitad del número). `_compute_name` (CCN 18, unas líneas
arriba) repite la misma cadena de `if/elif` con otros textos.

**Riesgo.** Bajo, pero agregar un tipo de plan obliga a tocar dos cadenas de `if/elif` y es fácil
olvidarse de una. Cobertura: 65 % (los tests usan un solo tipo de plan); `_compute_name`, 9 %.

**Propuesta.** Una sola tabla por tipo, `{tipo: [(etiqueta, campo), …]}`, que usen las dos funciones.
Agregar un tipo pasa a ser agregar una entrada. Las dos bajan a ~5.

### D · `sembradora.import.wizard._validate_parsed` — CCN 26, 45 líneas

[models/sembradora_import_wizard.py](../models/sembradora_import_wizard.py#L320) · Importador.

**Por qué / riesgo.** Una validación tras otra, sobre todos los archivos juntos. Complejidad del problema,
bien probada (cobertura 98 %).

**Propuesta.** Si se divide `_parse`, dividir también en `_validate_quantities()`,
`_validate_configs()` y `_validate_slugs()`. Prioridad baja.

### D · `faltantes_js` — CCN 25, 31 líneas

[tools/documentacion.py](../tools/documentacion.py#L150) · Verificador de documentación.

**Por qué / riesgo.** Lee JavaScript con expresiones regulares y busca el bloque `/** */` de cada
definición. Es una herramienta de desarrollo: si falla, falla un test, no producción.

**Propuesta.** Extraer `_bloque_doc_anterior(lineas, numero)`. Prioridad baja.

### D · `engineering.code.wizard._parse_input_file` — CCN 22, 37 líneas

[models/engineering_code_wizard.py](../models/engineering_code_wizard.py#L219) · Teamcenter.

**Por qué.** Dos formatos (Excel y CSV) en una función, con prueba de codificaciones y detección del
separador. Cobertura: 78 % (Excel y CSV).

**Propuesta.** `_rows_from_xlsx(bytes)` y `_rows_from_csv(bytes)`. El importador decodifica sus CSV por
su cuenta (`_read_files`): las dos lecturas se pueden unificar en una función del módulo.

### D · `_evaluateAccessoryRules` (configurador del vendedor) — CCN 22, 61 líneas

[static/src/components/configurador/configurador.js](../static/src/components/configurador/configurador.js#L607)

**Por qué.** Agrupa los accesorios por regla y después aplica exclusión e inclusión, todo en una función.

**Riesgo.** Bajo para los datos: `sale.order._cotizador_add_configuration()` vuelve a validar las reglas
en el servidor. Lo cubre el tour `cotizador_configurator_tour`.

**Propuesta.** `_groupAccessoriesByRule()` y un manejador por tipo de regla
(`_lockExcluded(state)`, `_lockUntriggered(state)`).

### D · `CotizadorWebsiteController.solicitar_cotizacion` — CCN 21, 39 líneas

[controllers/main.py](../controllers/main.py#L175) · Formulario público.

**Por qué.** Una cadena de guardas en orden (trampa para bots, captcha, token, datos, configuración,
límite de solicitudes), cada una con su salida. 6 de los 21 son el `or ''` de limpiar cada campo.

**Riesgo.** Bajo: se lee de arriba abajo y `tests/test_public_quote.py` prueba los rechazos (cobertura
84 %). El orden de las guardas importa (ver [Seguridad](seguridad.md)).

**Propuesta.** Extraer `_clean_contact(post)`, que devuelva los campos ya recortados. Prioridad baja:
la cadena de guardas es el estilo correcto para este caso.

### D · `engineering.code.wizard.action_generate_template` — CCN 21, 85 líneas

[models/engineering_code_wizard.py](../models/engineering_code_wizard.py#L76) · Teamcenter, paso 1.

**Por qué.** Tres orígenes de filas (variantes, configuraciones, producto cartesiano de valores) y dos
formatos de salida (Excel y CSV). Cobertura: 84 % (`tests/test_teamcenter.py`); lo único que los tests
no recorren son los dos orígenes del diseño anterior.

**Propuesta.** Los orígenes "configuraciones" y "producto cartesiano" son del diseño anterior: hoy cada
configuración tiene su variante, así que alcanza con las variantes. Borrarlos (sin compatibilidad hacia
atrás, ver [Arquitectura](arquitectura.md#decisiones-de-diseño-que-conviene-conocer)) y separar
`_write_xlsx()` / `_write_csv()` la deja en ~6.

### Rango C

Las 19 funciones C (lista completa más abajo) no necesitan cambios urgentes. Se repiten dos patrones:

- **Servicios RPC que arman el JSON de una pantalla** (`get_model_matrix`, `get_config_accessories`):
  recorren registros y deciden qué incluir. Se pueden dividir si crecen.
- **Inflación por `or`**: `_compute_name` y `_create_lead` (además tiene 11 parámetros: conviene pasarle un
  dict). `_sync_with_crm` bajó a B al separar `_crm_lead_changes`.

`sale.order._cotizador_add_configuration` (CCN 18) es la única C del núcleo: los tres caminos para cotizar
(configurador, CRM y tienda) terminan ahí. Los tests la recorren entera (100 %) y conviene que no crezca
más: lo nuevo, en funciones aparte.

## Mejoras priorizadas

Ordenadas por beneficio sobre esfuerzo. Todas tienen tests que las cubren: se pueden hacer sin miedo.

| # | Función | Cambio | Esfuerzo | CCN hoy → esperado |
|---|---|---|---|---|
| 1 | `action_select_line` + `_compute_name` | Una tabla de campos por tipo de plan | Bajo | 26 + 18 → ~5 + ~5 |
| 2 | `action_generate_template` | Borrar los orígenes del diseño anterior, separar Excel y CSV | Bajo | 21 → ~6 |
| 3 | `action_analyze_file` | Dividir en mapas, columnas y cruce; informe en QWeb | Medio | 57 → ninguna parte > 10 |
| 4 | `render` (tienda) | Una función por zona de la pantalla; `?.`; plantillas | Medio | 43 → ninguna parte > 8 |
| 5 | `_parse_input_file` | Excel y CSV aparte; una sola lectura de CSV con el importador | Bajo | 22 → ~8 |
| 6 | `_evaluateAccessoryRules` | Agrupar y un manejador por tipo de regla | Bajo | 22 → ~8 |
| 7 | `_parse` / `_validate_parsed` | Una función por tipo de fila y por grupo de validaciones | Medio | 42 / 26 → B–C cada parte |

Los puntos 3 y 5 conviene hacerlos junto con Pendientes #1 (la tabla de alias), cuando vuelva la
plantilla de Ingeniería.

## Reglas para el código nuevo

1. **CCN ≤ 10** (rango B) en toda función nueva. Si el problema pide más (una validación larga), dejar
   escrito por qué en el docstring.
2. **No hacer crecer una función C o peor**: lo nuevo, en una función aparte que se llame desde ahí.
3. **Una función, una tarea**: si el docstring necesita "y después…", son dos funciones.
4. **Tablas en vez de cadenas de `if/elif`** cuando se elige por un tipo (plan de pago, tipo de regla,
   tipo de ajuste).
5. **HTML en plantillas** (QWeb en Python y en JavaScript), no en f-strings: escapan solas y no suman
   caminos.
6. Al cambiar código, **regenerar este documento** y commitearlo junto.
7. **Estilos**: ver abajo.

### Estilos

Las plantillas (QWeb de la tienda y el portal, OWL del configurador) usan Bootstrap 5.3, el de Odoo 19.

- **Colores: una utilidad del tema en el markup** (`text-muted`, `text-danger`, `bg-light`…). Odoo las
  redefine según el contexto (dentro de un modal, sobre un fondo de color, en una combinación `o_cc`), y una
  clase propia con el color fijo no se entera.
- **Estructura repetida: una clase propia** (`o_cotizador_*`) en el SCSS: espaciado, tamaños, tipografía,
  bordes, disposición. Si la misma combinación de utilidades aparece dos veces, es una clase.
- **Sin `style=""`**, salvo valores que calcula el código (el ancho de la barra de progreso).
- **Sin `@extend` de utilidades**: arrastra todas sus variantes por contexto y el resultado depende del orden
  del bundle.
- **Antes de usar una clase, comprobar que existe** en el bundle donde se usa: las de Bootstrap 4
  (`font-weight-bold`, `ml-1`) y algunas de 5.3 (`bg-body` en el backend) no están, y no avisan.

| Archivo | Bundle | Qué estiliza |
|---|---|---|
| `static/src/scss/cotizador_frontend.scss` | `web.assets_frontend` | Configurador de la tienda, modal *Solicitar Cotización*, cotización en el portal. |
| `static/src/components/configurador/configurador.scss` | `web.assets_backend` | Configurador del vendedor. |

## Regenerar

Desde la carpeta del módulo (no necesita Odoo ni una base):

```bash
uv run --no-project --with lizard==1.25.0 python tools/complejidad.py
```

Reescribe solo lo que está entre los marcadores `complejidad:inicio` y `complejidad:fin`; el análisis de
arriba se actualiza a mano. Si una función de la sección *Puntos críticos* cambia de
rango, corregir su texto. Las cifras de *Estado general* son de noviembre de 2026.

La cobertura de tests se mide aparte, en una base de prueba:

```bash
python -m coverage run --source=addons/cotizador --omit='*/tests/*,*/scripts/*' \
    odoo-bin -d <base_de_prueba> -i cotizador --test-tags /cotizador --stop-after-init --http-port 8299
python -m coverage report --show-missing
```

<!-- complejidad:inicio (generado por tools/complejidad.py, no editar a mano) -->

## Resumen por área

| Área | Funciones | Líneas de código | CCN promedio | CCN máxima | CCN > 10 | A | B | C | D | E | F |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Servidor | 340 | 3852 | 5.1 | 57 | 27 | 234 | 79 | 16 | 9 | 1 | 1 |
| Navegador | 109 | 1115 | 3.1 | 43 | 3 | 97 | 9 | 1 | 1 | 0 | 1 |
| Tests | 346 | 3170 | 2.1 | 32 | 7 | 333 | 6 | 5 | 1 | 1 | 0 |
| **Total** | 795 | 8137 | 3.5 | 57 | 37 | 664 | 94 | 22 | 11 | 2 | 2 |

## Funciones que requieren atención (CCN > 10)

Ordenadas de mayor a menor complejidad.

| CCN | Rango | Función | Ubicación | Líneas de código | Parámetros |
|--:|:-:|---|---|--:|--:|
| 57 | F | `action_analyze_file` | [models/engineering_code_wizard.py:271](../models/engineering_code_wizard.py#L271) | 192 | 1 |
| 43 | F | `render` | [static/src/js/cotizador_sequential_configurator.js:197](../static/src/js/cotizador_sequential_configurator.js#L197) | 182 | 0 |
| 34 | E | `config_sheet_rows` | [models/config_sheet.py:257](../models/config_sheet.py#L257) | 58 | 1 |
| 32 | E | `_reparar` | [tests/test_prop_configurador.py:51](../tests/test_prop_configurador.py#L51) | 25 | 1 |
| 27 | D | `action_select_line` | [models/plan_pago.py:102](../models/plan_pago.py#L102) | 58 | 1 |
| 25 | D | `__init__` | [models/config_sheet.py:119](../models/config_sheet.py#L119) | 27 | 2 |
| 25 | D | `faltantes_js` | [tools/documentacion.py:150](../tools/documentacion.py#L150) | 31 | 0 |
| 23 | D | `_validate_parsed` | [models/sembradora_import_wizard.py:484](../models/sembradora_import_wizard.py#L484) | 38 | 2 |
| 23 | D | `_coherente` | [tests/test_prop_configurador.py:94](../tests/test_prop_configurador.py#L94) | 21 | 1 |
| 22 | D | `grids_from_xlsx` | [models/config_sheet.py:347](../models/config_sheet.py#L347) | 35 | 2 |
| 22 | D | `action_confirm` | [models/descuento_wizard.py:110](../models/descuento_wizard.py#L110) | 57 | 1 |
| 22 | D | `_parse_input_file` | [models/engineering_code_wizard.py:219](../models/engineering_code_wizard.py#L219) | 37 | 1 |
| 22 | D | `_parse_line` | [models/sembradora_import_wizard.py:411](../models/sembradora_import_wizard.py#L411) | 45 | 9 |
| 22 | D | `_applyAccessoryRules` | [static/src/components/configurador/configurador.js:772](../static/src/components/configurador/configurador.js#L772) | 64 | 0 |
| 21 | D | `validate_rule_set` | [models/sembradora_config.py:14](../models/sembradora_config.py#L14) | 34 | 1 |
| 20 | C | `action_generate_template` | [models/engineering_code_wizard.py:76](../models/engineering_code_wizard.py#L76) | 85 | 1 |
| 19 | C | `test_reglas_de_accesorios.propiedad` | [tests/test_prop_configurador.py:159](../tests/test_prop_configurador.py#L159) | 42 | 2 |
| 18 | C | `_compute_name` | [models/plan_pago.py:88](../models/plan_pago.py#L88) | 12 | 1 |
| 18 | C | `_cotizador_add_configuration` | [models/sale_order_inherit.py:952](../models/sale_order_inherit.py#L952) | 49 | 3 |
| 17 | C | `solicitar_cotizacion` | [controllers/main.py:204](../controllers/main.py#L204) | 44 | 2 |
| 16 | C | `_column_metadata` | [models/config_sheet.py:219](../models/config_sheet.py#L219) | 24 | 4 |
| 15 | C | `_parse` | [models/sembradora_import_wizard.py:307](../models/sembradora_import_wizard.py#L307) | 35 | 2 |
| 15 | C | `setup` | [static/src/js/cotizador_sequential_configurator.js:45](../static/src/js/cotizador_sequential_configurator.js#L45) | 51 | 0 |
| 15 | C | `_maquina_de_estados._hacer` | [tests/test_prop_visibilidad.py:72](../tests/test_prop_visibilidad.py#L72) | 26 | 5 |
| 14 | C | `get_model_matrix` | [models/configurator_service.py:83](../models/configurator_service.py#L83) | 62 | 3 |
| 14 | C | `_valida` | [tests/test_prop_configurador.py:126](../tests/test_prop_configurador.py#L126) | 13 | 2 |
| 13 | C | `get_config_accessories` | [models/configurator_service.py:165](../models/configurator_service.py#L165) | 47 | 3 |
| 13 | C | `_maquina_de_estados.una_linea_por_alicuota` | [tests/test_prop_cotizacion.py:208](../tests/test_prop_cotizacion.py#L208) | 17 | 1 |
| 13 | C | `_detalle` | [tools/documentacion.py:299](../tools/documentacion.py#L299) | 18 | 1 |
| 12 | C | `_cotizador_check_enlaces` | [models/sale_order_inherit.py:654](../models/sale_order_inherit.py#L654) | 14 | 2 |
| 11 | C | `_create_lead` | [controllers/main.py:266](../controllers/main.py#L266) | 29 | 11 |
| 11 | C | `_parse_deudas` | [models/bcra_service.py:96](../models/bcra_service.py#L96) | 26 | 1 |
| 11 | C | `grid_files` | [models/config_sheet.py:395](../models/config_sheet.py#L395) | 19 | 4 |
| 11 | C | `_sync_expected_revenue_from_orders` | [models/crm_lead_inherit.py:49](../models/crm_lead_inherit.py#L49) | 21 | 1 |
| 11 | C | `action_ver_bcra_wizard` | [models/sale_order_inherit.py:473](../models/sale_order_inherit.py#L473) | 47 | 1 |
| 11 | C | `_read_files` | [models/sembradora_import_wizard.py:256](../models/sembradora_import_wizard.py#L256) | 23 | 2 |
| 11 | C | `_referencia` | [tests/test_prop_nota_venta.py:34](../tests/test_prop_nota_venta.py#L34) | 21 | 1 |

## Por archivo

| Archivo | Funciones | Líneas de código | CCN promedio | CCN máxima | Peor rango | CCN > 10 |
|---|--:|--:|--:|--:|:-:|--:|
| [controllers/main.py](../controllers/main.py) | 18 | 171 | 3.8 | 17 | C | 2 |
| [models/bcra_service.py](../models/bcra_service.py) | 6 | 87 | 5.8 | 11 | C | 1 |
| [models/bcra_wizard.py](../models/bcra_wizard.py) | 1 | 2 | 1.0 | 1 | A | 0 |
| [models/config_sheet.py](../models/config_sheet.py) | 20 | 220 | 7.4 | 34 | E | 5 |
| [models/configurator_service.py](../models/configurator_service.py) | 4 | 167 | 10.8 | 14 | C | 2 |
| [models/crm_lead_inherit.py](../models/crm_lead_inherit.py) | 5 | 64 | 4.8 | 11 | C | 1 |
| [models/crm_team.py](../models/crm_team.py) | 4 | 40 | 4.2 | 8 | B | 0 |
| [models/descuento_wizard.py](../models/descuento_wizard.py) | 5 | 78 | 7.8 | 22 | D | 1 |
| [models/engineering_code_wizard.py](../models/engineering_code_wizard.py) | 6 | 367 | 18.5 | 57 | F | 3 |
| [models/equipo_usado_wizard.py](../models/equipo_usado_wizard.py) | 1 | 35 | 6.0 | 6 | B | 0 |
| [models/interfaz.py](../models/interfaz.py) | 3 | 10 | 1.0 | 1 | A | 0 |
| [models/ir_rule.py](../models/ir_rule.py) | 1 | 5 | 4.0 | 4 | A | 0 |
| [models/ir_ui_menu.py](../models/ir_ui_menu.py) | 4 | 16 | 2.5 | 4 | A | 0 |
| [models/nota_venta.py](../models/nota_venta.py) | 30 | 184 | 3.2 | 7 | B | 0 |
| [models/plan_pago.py](../models/plan_pago.py) | 4 | 79 | 12.2 | 27 | D | 2 |
| [models/product_attribute_inherit.py](../models/product_attribute_inherit.py) | 1 | 10 | 4.0 | 4 | A | 0 |
| [models/product_category_inherit.py](../models/product_category_inherit.py) | 1 | 11 | 3.0 | 3 | A | 0 |
| [models/product_template_inherit.py](../models/product_template_inherit.py) | 22 | 172 | 3.8 | 10 | B | 0 |
| [models/res_config_settings.py](../models/res_config_settings.py) | 3 | 19 | 2.0 | 3 | A | 0 |
| [models/res_partner.py](../models/res_partner.py) | 7 | 63 | 5.1 | 7 | B | 0 |
| [models/res_users.py](../models/res_users.py) | 7 | 47 | 4.0 | 7 | B | 0 |
| [models/sale_order_inherit.py](../models/sale_order_inherit.py) | 68 | 697 | 4.5 | 18 | C | 3 |
| [models/sale_report.py](../models/sale_report.py) | 2 | 7 | 1.0 | 1 | A | 0 |
| [models/sembradora_accessory_rule.py](../models/sembradora_accessory_rule.py) | 1 | 4 | 2.0 | 2 | A | 0 |
| [models/sembradora_config.py](../models/sembradora_config.py) | 17 | 230 | 4.6 | 21 | D | 1 |
| [models/sembradora_config_acc_line.py](../models/sembradora_config_acc_line.py) | 2 | 11 | 2.5 | 4 | A | 0 |
| [models/sembradora_import_wizard.py](../models/sembradora_import_wizard.py) | 65 | 732 | 5.5 | 23 | D | 4 |
| [static/src/components/bcra_alerta/bcra_alerta.js](../static/src/components/bcra_alerta/bcra_alerta.js) | 4 | 37 | 3.0 | 5 | A | 0 |
| [static/src/components/configurador/configurador.js](../static/src/components/configurador/configurador.js) | 76 | 690 | 3.0 | 22 | D | 1 |
| [static/src/js/cotizador_quote_form.js](../static/src/js/cotizador_quote_form.js) | 6 | 29 | 1.7 | 3 | A | 0 |
| [static/src/js/cotizador_sequential_configurator.js](../static/src/js/cotizador_sequential_configurator.js) | 23 | 359 | 4.0 | 43 | F | 2 |
| [static/tests/tours/cotizador_tours.js](../static/tests/tours/cotizador_tours.js) | 4 | 48 | 1.0 | 1 | A | 0 |
| [tests/common.py](../tests/common.py) | 10 | 35 | 1.2 | 2 | A | 0 |
| [tests/propiedades.py](../tests/propiedades.py) | 4 | 34 | 2.2 | 3 | A | 0 |
| [tests/test_cascade_variants.py](../tests/test_cascade_variants.py) | 19 | 178 | 1.6 | 5 | A | 0 |
| [tests/test_config_sheet.py](../tests/test_config_sheet.py) | 17 | 172 | 2.3 | 8 | B | 0 |
| [tests/test_configurator.py](../tests/test_configurator.py) | 16 | 200 | 2.1 | 5 | A | 0 |
| [tests/test_documentacion.py](../tests/test_documentacion.py) | 2 | 7 | 1.0 | 1 | A | 0 |
| [tests/test_externos_rpc.py](../tests/test_externos_rpc.py) | 9 | 126 | 2.6 | 5 | A | 0 |
| [tests/test_import_mirror.py](../tests/test_import_mirror.py) | 12 | 111 | 1.2 | 2 | A | 0 |
| [tests/test_importer.py](../tests/test_importer.py) | 16 | 152 | 1.4 | 3 | A | 0 |
| [tests/test_niveles_usuario.py](../tests/test_niveles_usuario.py) | 20 | 187 | 1.4 | 4 | A | 0 |
| [tests/test_nota_venta.py](../tests/test_nota_venta.py) | 12 | 189 | 1.2 | 3 | A | 0 |
| [tests/test_pantalla_cotizacion.py](../tests/test_pantalla_cotizacion.py) | 10 | 98 | 2.1 | 5 | A | 0 |
| [tests/test_prop_configurador.py](../tests/test_prop_configurador.py) | 8 | 140 | 12.8 | 32 | E | 4 |
| [tests/test_prop_cotizacion.py](../tests/test_prop_cotizacion.py) | 29 | 246 | 3.0 | 13 | C | 1 |
| [tests/test_prop_nota_venta.py](../tests/test_prop_nota_venta.py) | 23 | 214 | 3.0 | 11 | C | 1 |
| [tests/test_prop_visibilidad.py](../tests/test_prop_visibilidad.py) | 25 | 209 | 2.5 | 15 | C | 1 |
| [tests/test_public_quote.py](../tests/test_public_quote.py) | 13 | 92 | 1.3 | 2 | A | 0 |
| [tests/test_reporte_cotizacion.py](../tests/test_reporte_cotizacion.py) | 13 | 88 | 2.1 | 4 | A | 0 |
| [tests/test_review_fixes.py](../tests/test_review_fixes.py) | 13 | 100 | 1.2 | 2 | A | 0 |
| [tests/test_revision_53.py](../tests/test_revision_53.py) | 11 | 104 | 1.4 | 4 | A | 0 |
| [tests/test_teamcenter.py](../tests/test_teamcenter.py) | 19 | 142 | 1.7 | 5 | A | 0 |
| [tests/test_tours.py](../tests/test_tours.py) | 5 | 33 | 1.2 | 2 | A | 0 |
| [tests/test_validacion_al_guardar.py](../tests/test_validacion_al_guardar.py) | 12 | 64 | 1.2 | 2 | A | 0 |
| [tests/test_visibilidad_externos.py](../tests/test_visibilidad_externos.py) | 24 | 201 | 1.5 | 5 | A | 0 |
| [tools/complejidad.py](../tools/complejidad.py) | 11 | 100 | 4.0 | 8 | B | 0 |
| [tools/documentacion.py](../tools/documentacion.py) | 21 | 224 | 6.6 | 25 | D | 2 |

## Todas las funciones

Por archivo y en orden de aparición. Las funciones anónimas de JavaScript (callbacks) se miden aparte de la función que las contiene.

<details><summary><code>controllers/main.py</code> — 18 funciones, CCN máxima 17</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [47](../controllers/main.py#L47) | `_to_int` | 3 | A | 5 | 1 |
| [59](../controllers/main.py#L59) | `_to_text` | 2 | A | 4 | 2 |
| [71](../controllers/main.py#L71) | `_text_to_html` | 1 | A | 2 | 1 |
| [80](../controllers/main.py#L80) | `quote_only_mode` | 1 | A | 4 | 0 |
| [98](../controllers/main.py#L98) | `form_token` | 1 | A | 3 | 1 |
| [109](../controllers/main.py#L109) | `_check_form_token` | 4 | A | 9 | 2 |
| [126](../controllers/main.py#L126) | `_contact_domain` | 4 | A | 4 | 2 |
| [137](../controllers/main.py#L137) | `_is_rate_limited` | 6 | B | 12 | 4 |
| [161](../controllers/main.py#L161) | `_is_user_rate_limited` | 3 | A | 7 | 2 |
| [177](../controllers/main.py#L177) | `_quote_error_redirect` | 2 | A | 2 | 3 |
| [192](../controllers/main.py#L192) | `solicitud_recibida` | 1 | A | 2 | 2 |
| [204](../controllers/main.py#L204) | `solicitar_cotizacion` | 17 | C | 44 | 2 |
| [266](../controllers/main.py#L266) | `_create_lead` | 11 | C | 29 | 11 |
| [315](../controllers/main.py#L315) | `_create_order` | 5 | A | 27 | 5 |
| [365](../controllers/main.py#L365) | `shop_checkout` | 2 | A | 4 | 3 |
| [377](../controllers/main.py#L377) | `shop_payment` | 2 | A | 4 | 2 |
| [388](../controllers/main.py#L388) | `process_express_checkout` | 2 | A | 5 | 5 |
| [408](../controllers/main.py#L408) | `shop_payment_transaction` | 2 | A | 4 | 4 |

</details>

<details><summary><code>models/bcra_service.py</code> — 6 funciones, CCN máxima 11</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [52](../models/bcra_service.py#L52) | `sanitize_cuit` | 3 | A | 5 | 1 |
| [64](../models/bcra_service.py#L64) | `format_pesos` | 1 | A | 2 | 1 |
| [73](../models/bcra_service.py#L73) | `_fetch_results` | 4 | A | 13 | 2 |
| [96](../models/bcra_service.py#L96) | `_parse_deudas` | 11 | C | 26 | 1 |
| [132](../models/bcra_service.py#L132) | `_parse_cheques` | 6 | B | 11 | 1 |
| [151](../models/bcra_service.py#L151) | `consultar_bcra_completo` | 10 | B | 30 | 1 |

</details>

<details><summary><code>models/bcra_wizard.py</code> — 1 funciones, CCN máxima 1</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [20](../models/bcra_wizard.py#L20) | `_default_currency` | 1 | A | 2 | 1 |

</details>

<details><summary><code>models/config_sheet.py</code> — 20 funciones, CCN máxima 34</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [50](../models/config_sheet.py#L50) | `strip_accents` | 3 | A | 2 | 1 |
| [59](../models/config_sheet.py#L59) | `_upper_plain` | 1 | A | 2 | 1 |
| [68](../models/config_sheet.py#L68) | `format_number` | 2 | A | 4 | 1 |
| [79](../models/config_sheet.py#L79) | `cell_text` | 6 | B | 10 | 1 |
| [96](../models/config_sheet.py#L96) | `column_letter` | 2 | A | 7 | 1 |
| [119](../models/config_sheet.py#L119) | `__init__` | 25 | D | 27 | 2 |
| [151](../models/config_sheet.py#L151) | `__len__` | 1 | A | 2 | 1 |
| [158](../models/config_sheet.py#L158) | `text` | 3 | A | 2 | 3 |
| [167](../models/config_sheet.py#L167) | `price` | 5 | A | 5 | 3 |
| [179](../models/config_sheet.py#L179) | `is_empty_row` | 1 | A | 2 | 2 |
| [188](../models/config_sheet.py#L188) | `find_header_row` | 6 | B | 6 | 1 |
| [201](../models/config_sheet.py#L201) | `_attribute_header` | 1 | A | 2 | 1 |
| [210](../models/config_sheet.py#L210) | `_squash` | 1 | A | 2 | 1 |
| [219](../models/config_sheet.py#L219) | `_column_metadata` | 16 | C | 24 | 4 |
| [257](../models/config_sheet.py#L257) | `config_sheet_rows` | 34 | E | 58 | 1 |
| [338](../models/config_sheet.py#L338) | `_is_zero` | 2 | A | 2 | 1 |
| [347](../models/config_sheet.py#L347) | `grids_from_xlsx` | 22 | D | 35 | 2 |
| [395](../models/config_sheet.py#L395) | `grid_files` | 11 | C | 19 | 4 |
| [425](../models/config_sheet.py#L425) | `workbook_sheet_names` | 4 | A | 3 | 1 |
| [435](../models/config_sheet.py#L435) | `xlsx_sheet_names` | 2 | A | 6 | 1 |

</details>

<details><summary><code>models/configurator_service.py</code> — 4 funciones, CCN máxima 14</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [25](../models/configurator_service.py#L25) | `get_initial_data` | 10 | B | 38 | 2 |
| [83](../models/configurator_service.py#L83) | `get_model_matrix` | 14 | C | 62 | 3 |
| [165](../models/configurator_service.py#L165) | `get_config_accessories` | 13 | C | 47 | 3 |
| [228](../models/configurator_service.py#L228) | `confirm_configuration` | 6 | B | 20 | 5 |

</details>

<details><summary><code>models/crm_lead_inherit.py</code> — 5 funciones, CCN máxima 11</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [49](../models/crm_lead_inherit.py#L49) | `_sync_expected_revenue_from_orders` | 11 | C | 21 | 1 |
| [81](../models/crm_lead_inherit.py#L81) | `create` | 3 | A | 7 | 2 |
| [94](../models/crm_lead_inherit.py#L94) | `write` | 4 | A | 7 | 2 |
| [107](../models/crm_lead_inherit.py#L107) | `_cotizador_compartir_cliente` | 2 | A | 3 | 1 |
| [112](../models/crm_lead_inherit.py#L112) | `action_cotizador_create_quotation` | 4 | A | 26 | 1 |

</details>

<details><summary><code>models/crm_team.py</code> — 4 funciones, CCN máxima 8</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [34](../models/crm_team.py#L34) | `_compute_cotizador_supervisor_id` | 3 | A | 6 | 1 |
| [42](../models/crm_team.py#L42) | `_inverse_cotizador_supervisor_id` | 3 | A | 5 | 1 |
| [51](../models/crm_team.py#L51) | `_cotizador_enlazar_concesionarios` | 8 | B | 23 | 1 |
| [87](../models/crm_team.py#L87) | `_cotizador_sin_uso` | 3 | A | 6 | 1 |

</details>

<details><summary><code>models/descuento_wizard.py</code> — 5 funciones, CCN máxima 22</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [79](../models/descuento_wizard.py#L79) | `_compute_base_neto` | 3 | A | 4 | 1 |
| [86](../models/descuento_wizard.py#L86) | `_compute_monto_descuento` | 5 | A | 6 | 1 |
| [94](../models/descuento_wizard.py#L94) | `_inverse_monto_descuento` | 3 | A | 4 | 1 |
| [101](../models/descuento_wizard.py#L101) | `_onchange_nombre_sugerido` | 6 | B | 7 | 1 |
| [110](../models/descuento_wizard.py#L110) | `action_confirm` | 22 | D | 57 | 1 |

</details>

<details><summary><code>models/engineering_code_wizard.py</code> — 6 funciones, CCN máxima 57</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [76](../models/engineering_code_wizard.py#L76) | `action_generate_template` | 20 | C | 85 | 1 |
| [198](../models/engineering_code_wizard.py#L198) | `_clean_str` | 4 | A | 13 | 2 |
| [219](../models/engineering_code_wizard.py#L219) | `_parse_input_file` | 22 | D | 37 | 1 |
| [271](../models/engineering_code_wizard.py#L271) | `action_analyze_file` | 57 | F | 192 | 1 |
| [539](../models/engineering_code_wizard.py#L539) | `action_apply_codes` | 7 | B | 26 | 1 |
| [589](../models/engineering_code_wizard.py#L589) | `action_back_to_upload` | 1 | A | 14 | 1 |

</details>

<details><summary><code>models/equipo_usado_wizard.py</code> — 1 funciones, CCN máxima 6</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [39](../models/equipo_usado_wizard.py#L39) | `action_confirm` | 6 | B | 35 | 1 |

</details>

<details><summary><code>models/interfaz.py</code> — 3 funciones, CCN máxima 1</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [60](../models/interfaz.py#L60) | `_concesionarios_solo_admin` | 1 | A | 4 | 1 |
| [72](../models/interfaz.py#L72) | `_concesionarios_solo_admin` | 1 | A | 4 | 1 |
| [84](../models/interfaz.py#L84) | `_concesionarios_menus_solo_admin` | 1 | A | 2 | 1 |

</details>

<details><summary><code>models/ir_rule.py</code> — 1 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [21](../models/ir_rule.py#L21) | `_compute_domain` | 4 | A | 5 | 3 |

</details>

<details><summary><code>models/ir_ui_menu.py</code> — 4 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [29](../models/ir_ui_menu.py#L29) | `_cotizador_menus_ocultos` | 4 | A | 8 | 1 |
| [42](../models/ir_ui_menu.py#L42) | `_load_menus_blacklist` | 1 | A | 2 | 1 |
| [51](../models/ir_ui_menu.py#L51) | `_cotizador_menus_ocultos_ids` | 4 | A | 3 | 1 |
| [60](../models/ir_ui_menu.py#L60) | `get_user_roots` | 1 | A | 3 | 1 |

</details>

<details><summary><code>models/nota_venta.py</code> — 30 funciones, CCN máxima 7</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [29](../models/nota_venta.py#L29) | `formato_porcentaje` | 2 | A | 3 | 1 |
| [48](../models/nota_venta.py#L48) | `_anexo_opcion` | 2 | A | 2 | 2 |
| [55](../models/nota_venta.py#L55) | `_anexo_etiquetas` | 4 | A | 3 | 2 |
| [63](../models/nota_venta.py#L63) | `_anexo_registro` | 2 | A | 2 | 2 |
| [70](../models/nota_venta.py#L70) | `_anexo_registros` | 2 | A | 2 | 2 |
| [99](../models/nota_venta.py#L99) | `_check_porcentaje` | 3 | A | 7 | 1 |
| [143](../models/nota_venta.py#L143) | `_compute_importe` | 3 | A | 6 | 1 |
| [152](../models/nota_venta.py#L152) | `_compute_porcentaje_texto` | 3 | A | 4 | 1 |
| [159](../models/nota_venta.py#L159) | `_check_nv_comision` | 1 | A | 2 | 1 |
| [163](../models/nota_venta.py#L163) | `unlink` | 1 | A | 5 | 1 |
| [174](../models/nota_venta.py#L174) | `_check_pedido_confirmado` | 3 | A | 4 | 1 |
| [255](../models/nota_venta.py#L255) | `_compute_nv_numero` | 3 | A | 3 | 1 |
| [261](../models/nota_venta.py#L261) | `_compute_nv_plan` | 4 | A | 8 | 1 |
| [272](../models/nota_venta.py#L272) | `_compute_nv_bonificacion_pct_texto` | 4 | A | 6 | 1 |
| [280](../models/nota_venta.py#L280) | `_nv_ajustes_en_orden` | 1 | A | 5 | 1 |
| [291](../models/nota_venta.py#L291) | `_nv_cascada_ajustes` | 5 | A | 11 | 1 |
| [307](../models/nota_venta.py#L307) | `_nv_calculo` | 3 | A | 21 | 1 |
| [335](../models/nota_venta.py#L335) | `_compute_nv_totales` | 3 | A | 4 | 1 |
| [343](../models/nota_venta.py#L343) | `_compute_nv_comision` | 4 | A | 5 | 1 |
| [351](../models/nota_venta.py#L351) | `_check_nv_comision` | 4 | A | 10 | 1 |
| [369](../models/nota_venta.py#L369) | `_cotizador_update_adjustments` | 1 | A | 4 | 1 |
| [381](../models/nota_venta.py#L381) | `create` | 7 | B | 8 | 2 |
| [399](../models/nota_venta.py#L399) | `write` | 6 | B | 7 | 2 |
| [414](../models/nota_venta.py#L414) | `action_confirm` | 3 | A | 6 | 1 |
| [428](../models/nota_venta.py#L428) | `action_nv_cargar_anexo` | 3 | A | 10 | 1 |
| [446](../models/nota_venta.py#L446) | `action_nv_quitar_plan` | 1 | A | 4 | 1 |
| [455](../models/nota_venta.py#L455) | `_cotizador_anexo_filas` | 6 | B | 9 | 1 |
| [471](../models/nota_venta.py#L471) | `_cotizador_anexo_valor` | 5 | A | 8 | 1 |
| [485](../models/nota_venta.py#L485) | `action_imprimir_nota_venta` | 6 | B | 13 | 1 |
| [510](../models/nota_venta.py#L510) | `_check_line_unlink` | 2 | A | 2 | 1 |

</details>

<details><summary><code>models/plan_pago.py</code> — 4 funciones, CCN máxima 27</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [88](../models/plan_pago.py#L88) | `_compute_name` | 18 | C | 12 | 1 |
| [102](../models/plan_pago.py#L102) | `action_select_line` | 27 | D | 58 | 1 |
| [218](../models/plan_pago.py#L218) | `_compute_total_simulado` | 3 | A | 4 | 1 |
| [224](../models/plan_pago.py#L224) | `action_select_line` | 1 | A | 5 | 1 |

</details>

<details><summary><code>models/product_attribute_inherit.py</code> — 1 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [39](../models/product_attribute_inherit.py#L39) | `_onchange_name_cotizador_qty` | 4 | A | 10 | 1 |

</details>

<details><summary><code>models/product_category_inherit.py</code> — 1 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [26](../models/product_category_inherit.py#L26) | `_check_cotizador_qty_attribute_unique` | 3 | A | 11 | 1 |

</details>

<details><summary><code>models/product_template_inherit.py</code> — 22 funciones, CCN máxima 10</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [21](../models/product_template_inherit.py#L21) | `_in_category` | 5 | A | 2 | 2 |
| [81](../models/product_template_inherit.py#L81) | `_compute_cotizador_kind` | 2 | A | 6 | 1 |
| [94](../models/product_template_inherit.py#L94) | `_check_cotizador_modelo` | 1 | A | 3 | 1 |
| [103](../models/product_template_inherit.py#L103) | `_compute_available_attributes` | 2 | A | 3 | 1 |
| [108](../models/product_template_inherit.py#L108) | `get_config_description` | 10 | B | 13 | 2 |
| [133](../models/product_template_inherit.py#L133) | `action_open_engineering_wizard` | 1 | A | 9 | 1 |
| [147](../models/product_template_inherit.py#L147) | `get_sequential_configurator_json` | 7 | B | 36 | 1 |
| [196](../models/product_template_inherit.py#L196) | `_cotizador_config_index` | 2 | A | 3 | 2 |
| [209](../models/product_template_inherit.py#L209) | `_cotizador_find_config` | 3 | A | 7 | 2 |
| [222](../models/product_template_inherit.py#L222) | `_is_combination_possible` | 4 | A | 9 | 4 |
| [245](../models/product_template_inherit.py#L245) | `_create_variant_ids` | 2 | A | 4 | 1 |
| [257](../models/product_template_inherit.py#L257) | `_cotizador_sync_variants` | 3 | A | 4 | 1 |
| [267](../models/product_template_inherit.py#L267) | `_filter_combinations_impossible_by_config` | 8 | B | 11 | 3 |
| [295](../models/product_template_inherit.py#L295) | `_with_matrix_price` | 1 | A | 3 | 2 |
| [304](../models/product_template_inherit.py#L304) | `_get_product_price_context` | 3 | A | 7 | 2 |
| [318](../models/product_template_inherit.py#L318) | `_cotizador_convert_matrix_price` | 5 | A | 8 | 6 |
| [336](../models/product_template_inherit.py#L336) | `_cotizador_matrix_list_price` | 7 | B | 9 | 1 |
| [351](../models/product_template_inherit.py#L351) | `_price_compute` | 4 | A | 8 | 6 |
| [374](../models/product_template_inherit.py#L374) | `_with_matrix_price` | 1 | A | 3 | 2 |
| [383](../models/product_template_inherit.py#L383) | `_cotizador_matrix_list_price` | 5 | A | 11 | 1 |
| [400](../models/product_template_inherit.py#L400) | `_price_compute` | 4 | A | 10 | 6 |
| [463](../models/product_template_inherit.py#L463) | `_onchange_value_ids_name` | 3 | A | 3 | 1 |

</details>

<details><summary><code>models/res_config_settings.py</code> — 3 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [73](../models/res_config_settings.py#L73) | `_compute_cotizador_captcha_configured` | 3 | A | 5 | 1 |
| [80](../models/res_config_settings.py#L80) | `set_values` | 2 | A | 6 | 1 |
| [88](../models/res_config_settings.py#L88) | `get_values` | 1 | A | 8 | 1 |

</details>

<details><summary><code>models/res_partner.py</code> — 7 funciones, CCN máxima 7</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [22](../models/res_partner.py#L22) | `_solo_digitos` | 2 | A | 2 | 1 |
| [43](../models/res_partner.py#L43) | `_cotizador_es_externo` | 2 | A | 2 | 1 |
| [51](../models/res_partner.py#L51) | `create` | 7 | B | 11 | 2 |
| [70](../models/res_partner.py#L70) | `write` | 7 | B | 10 | 2 |
| [90](../models/res_partner.py#L90) | `_cotizador_check_cuit_repetido` | 7 | B | 16 | 1 |
| [114](../models/res_partner.py#L114) | `_cotizador_compartir_con` | 7 | B | 9 | 2 |
| [135](../models/res_partner.py#L135) | `_cotizador_compartir_existentes` | 4 | A | 13 | 1 |

</details>

<details><summary><code>models/res_users.py</code> — 7 funciones, CCN máxima 7</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [19](../models/res_users.py#L19) | `_cotizador_es_externo` | 1 | A | 3 | 1 |
| [27](../models/res_users.py#L27) | `_cotizador_concesionarios` | 1 | A | 5 | 1 |
| [37](../models/res_users.py#L37) | `_cotizador_correo_es_interno` | 7 | B | 8 | 1 |
| [52](../models/res_users.py#L52) | `_cotizador_marcar_externos` | 6 | B | 9 | 1 |
| [69](../models/res_users.py#L69) | `create` | 3 | A | 6 | 2 |
| [82](../models/res_users.py#L82) | `_cotizador_inicio_en_apps` | 6 | B | 8 | 1 |
| [100](../models/res_users.py#L100) | `write` | 4 | A | 8 | 2 |

</details>

<details><summary><code>models/sale_order_inherit.py</code> — 68 funciones, CCN máxima 18</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [44](../models/sale_order_inherit.py#L44) | `_default_condiciones_generales` | 1 | A | 5 | 1 |
| [75](../models/sale_order_inherit.py#L75) | `_default_portal_confirmation_mode` | 1 | A | 4 | 1 |
| [124](../models/sale_order_inherit.py#L124) | `_get_maquina_template` | 1 | A | 3 | 1 |
| [133](../models/sale_order_inherit.py#L133) | `_compute_equipo_cotizado_id` | 4 | A | 7 | 1 |
| [231](../models/sale_order_inherit.py#L231) | `_compute_totales_cotizador` | 2 | A | 26 | 1 |
| [265](../models/sale_order_inherit.py#L265) | `_cotizador_sequence_in_section` | 7 | B | 15 | 3 |
| [291](../models/sale_order_inherit.py#L291) | `_cotizador_next_ajuste` | 2 | A | 3 | 1 |
| [296](../models/sale_order_inherit.py#L296) | `_cotizador_tax_groups` | 6 | B | 10 | 2 |
| [315](../models/sale_order_inherit.py#L315) | `_cotizador_update_adjustments` | 8 | B | 9 | 1 |
| [336](../models/sale_order_inherit.py#L336) | `_cotizador_reprice_adjustments` | 8 | B | 13 | 2 |
| [354](../models/sale_order_inherit.py#L354) | `_cotizador_sync_adjustment_groups` | 4 | A | 5 | 2 |
| [369](../models/sale_order_inherit.py#L369) | `_cotizador_sync_adjustment` | 10 | B | 14 | 3 |
| [392](../models/sale_order_inherit.py#L392) | `_recompute_prices` | 1 | A | 3 | 1 |
| [402](../models/sale_order_inherit.py#L402) | `_recompute_taxes` | 1 | A | 3 | 1 |
| [411](../models/sale_order_inherit.py#L411) | `_cotizador_simulate_plan` | 3 | A | 7 | 2 |
| [436](../models/sale_order_inherit.py#L436) | `_compute_cotizador_muestra_cantidad` | 4 | A | 4 | 1 |
| [443](../models/sale_order_inherit.py#L443) | `_compute_lineas_especiales` | 2 | A | 4 | 1 |
| [452](../models/sale_order_inherit.py#L452) | `cotizador_bcra_alerta` | 4 | A | 10 | 2 |
| [473](../models/sale_order_inherit.py#L473) | `action_ver_bcra_wizard` | 11 | C | 47 | 1 |
| [533](../models/sale_order_inherit.py#L533) | `_sync_with_crm` | 8 | B | 22 | 1 |
| [569](../models/sale_order_inherit.py#L569) | `_crm_lead_changes` | 6 | B | 10 | 2 |
| [586](../models/sale_order_inherit.py#L586) | `_onchange_equipo_cotizado_id_pricelist` | 3 | A | 4 | 1 |
| [593](../models/sale_order_inherit.py#L593) | `create` | 5 | A | 13 | 2 |
| [616](../models/sale_order_inherit.py#L616) | `write` | 6 | B | 10 | 2 |
| [639](../models/sale_order_inherit.py#L639) | `_cotizador_default_vals` | 7 | B | 10 | 2 |
| [654](../models/sale_order_inherit.py#L654) | `_cotizador_check_enlaces` | 12 | C | 14 | 2 |
| [686](../models/sale_order_inherit.py#L686) | `_cotizador_sync_ingreso_esperado` | 2 | A | 4 | 1 |
| [697](../models/sale_order_inherit.py#L697) | `_cotizador_compartir_cliente` | 2 | A | 4 | 1 |
| [704](../models/sale_order_inherit.py#L704) | `_check_portal_confirmation_editable` | 3 | A | 6 | 1 |
| [717](../models/sale_order_inherit.py#L717) | `action_enable_portal_confirmation` | 2 | A | 14 | 1 |
| [736](../models/sale_order_inherit.py#L736) | `action_disable_portal_confirmation` | 2 | A | 13 | 1 |
| [754](../models/sale_order_inherit.py#L754) | `_has_to_be_signed` | 5 | A | 10 | 1 |
| [770](../models/sale_order_inherit.py#L770) | `_has_to_be_paid` | 5 | A | 10 | 1 |
| [786](../models/sale_order_inherit.py#L786) | `_confirmation_error_message` | 10 | B | 16 | 1 |
| [807](../models/sale_order_inherit.py#L807) | `action_confirm` | 8 | B | 21 | 1 |
| [839](../models/sale_order_inherit.py#L839) | `_cotizador_print` | 1 | A | 4 | 2 |
| [851](../models/sale_order_inherit.py#L851) | `print_quotation` | 2 | A | 2 | 1 |
| [860](../models/sale_order_inherit.py#L860) | `_cotizador_price_date` | 2 | A | 2 | 1 |
| [867](../models/sale_order_inherit.py#L867) | `_cotizador_machine_price` | 1 | A | 6 | 2 |
| [879](../models/sale_order_inherit.py#L879) | `_cotizador_accessory_price` | 1 | A | 6 | 2 |
| [892](../models/sale_order_inherit.py#L892) | `_cotizador_check_configuraciones` | 9 | B | 17 | 1 |
| [924](../models/sale_order_inherit.py#L924) | `_cotizador_check_bloque` | 8 | B | 20 | 3 |
| [952](../models/sale_order_inherit.py#L952) | `_cotizador_add_configuration` | 18 | C | 49 | 3 |
| [1033](../models/sale_order_inherit.py#L1033) | `_cotizador_machine_blocks` | 9 | B | 19 | 1 |
| [1060](../models/sale_order_inherit.py#L1060) | `_cotizador_machines_data` | 8 | B | 19 | 1 |
| [1088](../models/sale_order_inherit.py#L1088) | `_cotizador_replace_configuration` | 7 | B | 18 | 4 |
| [1121](../models/sale_order_inherit.py#L1121) | `_cotizador_swap_block` | 5 | A | 11 | 4 |
| [1142](../models/sale_order_inherit.py#L1142) | `action_open_config_wizard` | 3 | A | 14 | 1 |
| [1161](../models/sale_order_inherit.py#L1161) | `action_open_plan_pago_wizard` | 2 | A | 25 | 1 |
| [1191](../models/sale_order_inherit.py#L1191) | `action_open_equipo_usado_wizard` | 5 | A | 12 | 1 |
| [1209](../models/sale_order_inherit.py#L1209) | `action_open_descuento_wizard` | 5 | A | 12 | 1 |
| [1227](../models/sale_order_inherit.py#L1227) | `action_open_discount_wizard` | 1 | A | 2 | 1 |
| [1234](../models/sale_order_inherit.py#L1234) | `action_open_recargo_wizard` | 1 | A | 5 | 1 |
| [1299](../models/sale_order_inherit.py#L1299) | `_is_cotizador_product_line` | 5 | A | 4 | 1 |
| [1308](../models/sale_order_inherit.py#L1308) | `_compute_price_unit` | 4 | A | 3 | 1 |
| [1317](../models/sale_order_inherit.py#L1317) | `_cotizador_block_role` | 5 | A | 9 | 1 |
| [1333](../models/sale_order_inherit.py#L1333) | `_cotizador_impuestos_fijos` | 6 | B | 5 | 1 |
| [1346](../models/sale_order_inherit.py#L1346) | `_compute_tax_ids` | 2 | A | 5 | 1 |
| [1358](../models/sale_order_inherit.py#L1358) | `_get_product_price_context` | 3 | A | 5 | 1 |
| [1372](../models/sale_order_inherit.py#L1372) | `create` | 3 | A | 8 | 2 |
| [1387](../models/sale_order_inherit.py#L1387) | `write` | 6 | B | 9 | 2 |
| [1404](../models/sale_order_inherit.py#L1404) | `unlink` | 3 | A | 9 | 1 |
| [1419](../models/sale_order_inherit.py#L1419) | `_get_parent_order` | 7 | B | 14 | 1 |
| [1439](../models/sale_order_inherit.py#L1439) | `action_open_config_wizard` | 1 | A | 2 | 1 |
| [1446](../models/sale_order_inherit.py#L1446) | `action_open_equipo_usado_wizard` | 1 | A | 2 | 1 |
| [1453](../models/sale_order_inherit.py#L1453) | `action_open_descuento_wizard` | 1 | A | 2 | 1 |
| [1460](../models/sale_order_inherit.py#L1460) | `action_open_discount_wizard` | 1 | A | 2 | 1 |
| [1467](../models/sale_order_inherit.py#L1467) | `action_open_recargo_wizard` | 1 | A | 2 | 1 |

</details>

<details><summary><code>models/sale_report.py</code> — 2 funciones, CCN máxima 1</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [14](../models/sale_report.py#L14) | `_select_additional_fields` | 1 | A | 4 | 1 |
| [23](../models/sale_report.py#L23) | `_group_by_sale` | 1 | A | 3 | 1 |

</details>

<details><summary><code>models/sembradora_accessory_rule.py</code> — 1 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [48](../models/sembradora_accessory_rule.py#L48) | `_compute_display_name` | 2 | A | 4 | 1 |

</details>

<details><summary><code>models/sembradora_config.py</code> — 17 funciones, CCN máxima 21</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [14](../models/sembradora_config.py#L14) | `validate_rule_set` | 21 | D | 34 | 1 |
| [111](../models/sembradora_config.py#L111) | `_compute_description` | 6 | B | 10 | 1 |
| [127](../models/sembradora_config.py#L127) | `_compute_name` | 2 | A | 4 | 1 |
| [134](../models/sembradora_config.py#L134) | `create` | 1 | A | 5 | 2 |
| [145](../models/sembradora_config.py#L145) | `write` | 3 | A | 8 | 2 |
| [160](../models/sembradora_config.py#L160) | `unlink` | 1 | A | 6 | 1 |
| [173](../models/sembradora_config.py#L173) | `_check_complete_combination` | 5 | A | 12 | 1 |
| [195](../models/sembradora_config.py#L195) | `_check_unique_combination` | 2 | A | 28 | 1 |
| [232](../models/sembradora_config.py#L232) | `_check_accessories_modelo` | 1 | A | 2 | 1 |
| [240](../models/sembradora_config.py#L240) | `_check_accessories` | 7 | B | 13 | 1 |
| [259](../models/sembradora_config.py#L259) | `_rule_set_lines` | 3 | A | 8 | 1 |
| [276](../models/sembradora_config.py#L276) | `_get_accessory_offer` | 8 | B | 36 | 1 |
| [333](../models/sembradora_config.py#L333) | `_get_default_accessory_lines` | 1 | A | 3 | 1 |
| [343](../models/sembradora_config.py#L343) | `_check_accessory_selection` | 9 | B | 28 | 2 |
| [382](../models/sembradora_config.py#L382) | `_get_variant` | 3 | A | 15 | 1 |
| [395](../models/sembradora_config.py#L395) | `_get_variant.find` | 1 | A | 6 | 0 |
| [415](../models/sembradora_config.py#L415) | `_get_variant_description` | 4 | A | 12 | 1 |

</details>

<details><summary><code>models/sembradora_config_acc_line.py</code> — 2 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [64](../models/sembradora_config_acc_line.py#L64) | `_check_config_rules` | 1 | A | 2 | 1 |
| [73](../models/sembradora_config_acc_line.py#L73) | `_check_product_modelo` | 4 | A | 9 | 1 |

</details>

<details><summary><code>models/sembradora_import_wizard.py</code> — 65 funciones, CCN máxima 23</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [74](../models/sembradora_import_wizard.py#L74) | `slugify` | 1 | A | 2 | 1 |
| [83](../models/sembradora_import_wizard.py#L83) | `first_number` | 3 | A | 3 | 1 |
| [93](../models/sembradora_import_wizard.py#L93) | `price_currency_codes` | 2 | A | 2 | 1 |
| [102](../models/sembradora_import_wizard.py#L102) | `header_error` | 10 | B | 13 | 1 |
| [122](../models/sembradora_import_wizard.py#L122) | `single_number` | 5 | A | 5 | 1 |
| [135](../models/sembradora_import_wizard.py#L135) | `parse_price` | 8 | B | 17 | 1 |
| [220](../models/sembradora_import_wizard.py#L220) | `_onchange_csv_file_ids` | 5 | A | 3 | 1 |
| [225](../models/sembradora_import_wizard.py#L225) | `_set_sheets` | 6 | B | 10 | 2 |
| [240](../models/sembradora_import_wizard.py#L240) | `_selected_sheets` | 5 | A | 5 | 2 |
| [256](../models/sembradora_import_wizard.py#L256) | `_read_files` | 11 | C | 23 | 2 |
| [291](../models/sembradora_import_wizard.py#L291) | `_files_from_grids` | 2 | A | 5 | 4 |
| [307](../models/sembradora_import_wizard.py#L307) | `_parse` | 15 | C | 35 | 2 |
| [356](../models/sembradora_import_wizard.py#L356) | `_parse_header` | 6 | B | 12 | 5 |
| [377](../models/sembradora_import_wizard.py#L377) | `_parse_base` | 9 | B | 24 | 6 |
| [411](../models/sembradora_import_wizard.py#L411) | `_parse_line` | 22 | D | 45 | 9 |
| [470](../models/sembradora_import_wizard.py#L470) | `_check_price_currency` | 3 | A | 6 | 4 |
| [484](../models/sembradora_import_wizard.py#L484) | `_validate_parsed` | 23 | D | 38 | 2 |
| [520](../models/sembradora_import_wizard.py#L520) | `_validate_parsed.check_slugs` | 3 | A | 7 | 2 |
| [541](../models/sembradora_import_wizard.py#L541) | `_validate_parsed.check_ids` | 3 | A | 8 | 2 |
| [565](../models/sembradora_import_wizard.py#L565) | `_xmlid_name` | 2 | A | 2 | 3 |
| [574](../models/sembradora_import_wizard.py#L574) | `_find` | 3 | A | 3 | 3 |
| [584](../models/sembradora_import_wizard.py#L584) | `_find_or_create` | 2 | A | 6 | 4 |
| [598](../models/sembradora_import_wizard.py#L598) | `_match_configs` | 8 | B | 14 | 3 |
| [622](../models/sembradora_import_wizard.py#L622) | `_register_xmlid` | 2 | A | 8 | 4 |
| [651](../models/sembradora_import_wizard.py#L651) | `_plan_changes` | 3 | A | 11 | 2 |
| [669](../models/sembradora_import_wizard.py#L669) | `_rule_type_labels` | 1 | A | 3 | 1 |
| [674](../models/sembradora_import_wizard.py#L674) | `_plan_master_data` | 10 | B | 10 | 3 |
| [691](../models/sembradora_import_wizard.py#L691) | `_planned_templates` | 4 | A | 3 | 2 |
| [700](../models/sembradora_import_wizard.py#L700) | `_plan_machine` | 5 | A | 10 | 5 |
| [721](../models/sembradora_import_wizard.py#L721) | `_plan_configs` | 4 | A | 16 | 5 |
| [746](../models/sembradora_import_wizard.py#L746) | `_stale_configs` | 2 | A | 3 | 3 |
| [756](../models/sembradora_import_wizard.py#L756) | `_config_changes` | 5 | A | 7 | 4 |
| [771](../models/sembradora_import_wizard.py#L771) | `_line_changes` | 8 | B | 13 | 4 |
| [792](../models/sembradora_import_wizard.py#L792) | `_line_diff` | 8 | B | 12 | 3 |
| [812](../models/sembradora_import_wizard.py#L812) | `_rules_text` | 3 | A | 3 | 2 |
| [818](../models/sembradora_import_wizard.py#L818) | `_plan_accessories` | 9 | B | 11 | 4 |
| [838](../models/sembradora_import_wizard.py#L838) | `_accessories_changes` | 3 | A | 6 | 4 |
| [852](../models/sembradora_import_wizard.py#L852) | `_accessory_changes` | 7 | B | 12 | 5 |
| [874](../models/sembradora_import_wizard.py#L874) | `_stale_accessories` | 2 | A | 3 | 3 |
| [884](../models/sembradora_import_wizard.py#L884) | `_plan_attribute_lines` | 6 | B | 13 | 4 |
| [908](../models/sembradora_import_wizard.py#L908) | `_wanted_attribute_values` | 3 | A | 6 | 3 |
| [921](../models/sembradora_import_wizard.py#L921) | `_stale_rules` | 5 | A | 10 | 3 |
| [942](../models/sembradora_import_wizard.py#L942) | `_amount` | 1 | A | 2 | 2 |
| [954](../models/sembradora_import_wizard.py#L954) | `action_analyze` | 3 | A | 5 | 1 |
| [965](../models/sembradora_import_wizard.py#L965) | `_analyze` | 5 | A | 16 | 4 |
| [990](../models/sembradora_import_wizard.py#L990) | `_normalized_csv` | 7 | B | 10 | 2 |
| [1006](../models/sembradora_import_wizard.py#L1006) | `action_back_to_upload` | 1 | A | 4 | 1 |
| [1015](../models/sembradora_import_wizard.py#L1015) | `_reopen` | 1 | A | 8 | 1 |
| [1028](../models/sembradora_import_wizard.py#L1028) | `_build_analysis_html` | 10 | B | 21 | 4 |
| [1057](../models/sembradora_import_wizard.py#L1057) | `_changes_html` | 6 | B | 18 | 2 |
| [1083](../models/sembradora_import_wizard.py#L1083) | `_machine_changes_html` | 4 | A | 14 | 2 |
| [1103](../models/sembradora_import_wizard.py#L1103) | `_html_details` | 2 | A | 5 | 3 |
| [1115](../models/sembradora_import_wizard.py#L1115) | `_html_list` | 4 | A | 6 | 3 |
| [1132](../models/sembradora_import_wizard.py#L1132) | `action_import` | 4 | A | 29 | 1 |
| [1180](../models/sembradora_import_wizard.py#L1180) | `_delete_stale_configs` | 4 | A | 5 | 3 |
| [1195](../models/sembradora_import_wizard.py#L1195) | `_archive_stale_accessories` | 4 | A | 5 | 3 |
| [1209](../models/sembradora_import_wizard.py#L1209) | `_log_changes` | 4 | A | 11 | 3 |
| [1226](../models/sembradora_import_wizard.py#L1226) | `_import_attributes` | 7 | B | 21 | 2 |
| [1253](../models/sembradora_import_wizard.py#L1253) | `_import_qty_categories` | 5 | A | 12 | 3 |
| [1273](../models/sembradora_import_wizard.py#L1273) | `_import_models` | 10 | B | 26 | 3 |
| [1309](../models/sembradora_import_wizard.py#L1309) | `_import_accessories` | 6 | B | 20 | 4 |
| [1341](../models/sembradora_import_wizard.py#L1341) | `_import_rules` | 4 | A | 12 | 2 |
| [1361](../models/sembradora_import_wizard.py#L1361) | `_import_configs` | 8 | B | 19 | 7 |
| [1394](../models/sembradora_import_wizard.py#L1394) | `_line_commands` | 3 | A | 8 | 5 |
| [1411](../models/sembradora_import_wizard.py#L1411) | `_changed_config_vals` | 5 | A | 7 | 3 |

</details>

<details><summary><code>static/src/components/bcra_alerta/bcra_alerta.js</code> — 4 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [29](../static/src/components/bcra_alerta/bcra_alerta.js#L29) | `setup` | 1 | A | 8 | 0 |
| [35](../static/src/components/bcra_alerta/bcra_alerta.js#L35) | `(anónima)` | 1 | A | 1 | 1 |
| [43](../static/src/components/bcra_alerta/bcra_alerta.js#L43) | `alCambiarRegistro` | 5 | A | 12 | 1 |
| [61](../static/src/components/bcra_alerta/bcra_alerta.js#L61) | `consultar` | 5 | A | 16 | 1 |

</details>

<details><summary><code>static/src/components/configurador/configurador.js</code> — 76 funciones, CCN máxima 22</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [42](../static/src/components/configurador/configurador.js#L42) | `setup` | 10 | B | 45 | 0 |
| [100](../static/src/components/configurador/configurador.js#L100) | `(anónima)` | 1 | A | 3 | 0 |
| [104](../static/src/components/configurador/configurador.js#L104) | `(anónima)` | 1 | A | 5 | 0 |
| [106](../static/src/components/configurador/configurador.js#L106) | `this._handleResize` | 1 | A | 1 | 0 |
| [110](../static/src/components/configurador/configurador.js#L110) | `(anónima)` | 1 | A | 3 | 0 |
| [114](../static/src/components/configurador/configurador.js#L114) | `(anónima)` | 2 | A | 5 | 0 |
| [125](../static/src/components/configurador/configurador.js#L125) | `updateTextScroll` | 3 | A | 4 | 0 |
| [127](../static/src/components/configurador/configurador.js#L127) | `(anónima)` | 6 | B | 15 | 0 |
| [145](../static/src/components/configurador/configurador.js#L145) | `toggleMobileSummary` | 2 | A | 6 | 0 |
| [153](../static/src/components/configurador/configurador.js#L153) | `closeMobileSummary` | 1 | A | 3 | 0 |
| [164](../static/src/components/configurador/configurador.js#L164) | `loadInitialData` | 9 | B | 36 | 0 |
| [213](../static/src/components/configurador/configurador.js#L213) | `startEdit` | 7 | B | 25 | 1 |
| [214](../static/src/components/configurador/configurador.js#L214) | `(anónima)` | 1 | A | 1 | 1 |
| [227](../static/src/components/configurador/configurador.js#L227) | `(anónima)` | 1 | A | 1 | 1 |
| [227](../static/src/components/configurador/configurador.js#L227) | `(anónima)` | 1 | A | 1 | 1 |
| [228](../static/src/components/configurador/configurador.js#L228) | `(anónima)` | 1 | A | 1 | 1 |
| [229](../static/src/components/configurador/configurador.js#L229) | `(anónima)` | 1 | A | 1 | 1 |
| [245](../static/src/components/configurador/configurador.js#L245) | `_warnEditChanges` | 4 | A | 11 | 2 |
| [262](../static/src/components/configurador/configurador.js#L262) | `_restoreAccessories` | 5 | A | 16 | 1 |
| [269](../static/src/components/configurador/configurador.js#L269) | `(anónima)` | 1 | A | 1 | 1 |
| [270](../static/src/components/configurador/configurador.js#L270) | `(anónima)` | 1 | A | 1 | 1 |
| [280](../static/src/components/configurador/configurador.js#L280) | `addAnotherMachine` | 3 | A | 11 | 0 |
| [299](../static/src/components/configurador/configurador.js#L299) | `formatCurrency` | 5 | A | 11 | 1 |
| [317](../static/src/components/configurador/configurador.js#L317) | `get filteredModels` | 3 | A | 8 | 0 |
| [322](../static/src/components/configurador/configurador.js#L322) | `(anónima)` | 3 | A | 2 | 1 |
| [334](../static/src/components/configurador/configurador.js#L334) | `selectModel` | 10 | B | 47 | 1 |
| [389](../static/src/components/configurador/configurador.js#L389) | `goToModelSelection` | 1 | A | 3 | 0 |
| [394](../static/src/components/configurador/configurador.js#L394) | `goToAttributes` | 2 | A | 5 | 0 |
| [401](../static/src/components/configurador/configurador.js#L401) | `goToAccessories` | 3 | A | 5 | 0 |
| [416](../static/src/components/configurador/configurador.js#L416) | `getAvailableValuesForAttribute` | 6 | B | 23 | 1 |
| [425](../static/src/components/configurador/configurador.js#L425) | `(anónima)` | 1 | A | 1 | 1 |
| [436](../static/src/components/configurador/configurador.js#L436) | `(anónima)` | 2 | A | 13 | 1 |
| [441](../static/src/components/configurador/configurador.js#L441) | `(anónima)` | 1 | A | 1 | 1 |
| [454](../static/src/components/configurador/configurador.js#L454) | `(anónima)` | 1 | A | 1 | 2 |
| [464](../static/src/components/configurador/configurador.js#L464) | `get activeTreeIndex` | 2 | A | 4 | 0 |
| [465](../static/src/components/configurador/configurador.js#L465) | `(anónima)` | 1 | A | 1 | 1 |
| [474](../static/src/components/configurador/configurador.js#L474) | `getSelectedValueName` | 4 | A | 8 | 1 |
| [477](../static/src/components/configurador/configurador.js#L477) | `(anónima)` | 1 | A | 1 | 1 |
| [479](../static/src/components/configurador/configurador.js#L479) | `(anónima)` | 1 | A | 1 | 1 |
| [487](../static/src/components/configurador/configurador.js#L487) | `editAttributeNode` | 2 | A | 6 | 1 |
| [500](../static/src/components/configurador/configurador.js#L500) | `selectAttributeValue` | 4 | A | 13 | 2 |
| [501](../static/src/components/configurador/configurador.js#L501) | `(anónima)` | 1 | A | 1 | 1 |
| [523](../static/src/components/configurador/configurador.js#L523) | `_evaluateSequentialAttributes` | 10 | B | 40 | 0 |
| [532](../static/src/components/configurador/configurador.js#L532) | `(anónima)` | 1 | A | 1 | 1 |
| [547](../static/src/components/configurador/configurador.js#L547) | `(anónima)` | 1 | A | 1 | 1 |
| [551](../static/src/components/configurador/configurador.js#L551) | `(anónima)` | 1 | A | 1 | 1 |
| [580](../static/src/components/configurador/configurador.js#L580) | `loadAccessories` | 7 | B | 28 | 1 |
| [614](../static/src/components/configurador/configurador.js#L614) | `_showAccessories` | 4 | A | 15 | 1 |
| [620](../static/src/components/configurador/configurador.js#L620) | `(anónima)` | 1 | A | 1 | 1 |
| [623](../static/src/components/configurador/configurador.js#L623) | `(anónima)` | 1 | A | 1 | 1 |
| [634](../static/src/components/configurador/configurador.js#L634) | `_accessoriesFailed` | 2 | A | 11 | 0 |
| [647](../static/src/components/configurador/configurador.js#L647) | `_clearConfiguration` | 1 | A | 9 | 0 |
| [661](../static/src/components/configurador/configurador.js#L661) | `get choiceGroups` | 5 | A | 14 | 0 |
| [671](../static/src/components/configurador/configurador.js#L671) | `(anónima)` | 1 | A | 1 | 2 |
| [681](../static/src/components/configurador/configurador.js#L681) | `formatDelta` | 3 | A | 4 | 1 |
| [692](../static/src/components/configurador/configurador.js#L692) | `selectChoice` | 4 | A | 10 | 1 |
| [708](../static/src/components/configurador/configurador.js#L708) | `get filteredAccessories` | 4 | A | 14 | 0 |
| [710](../static/src/components/configurador/configurador.js#L710) | `(anónima)` | 1 | A | 1 | 1 |
| [712](../static/src/components/configurador/configurador.js#L712) | `(anónima)` | 1 | A | 1 | 1 |
| [718](../static/src/components/configurador/configurador.js#L718) | `(anónima)` | 3 | A | 2 | 1 |
| [729](../static/src/components/configurador/configurador.js#L729) | `setActiveCategory` | 1 | A | 3 | 1 |
| [738](../static/src/components/configurador/configurador.js#L738) | `toggleAccessory` | 4 | A | 10 | 1 |
| [739](../static/src/components/configurador/configurador.js#L739) | `(anónima)` | 1 | A | 1 | 1 |
| [762](../static/src/components/configurador/configurador.js#L762) | `_evaluateAccessoryRules` | 3 | A | 3 | 0 |
| [772](../static/src/components/configurador/configurador.js#L772) | `_applyAccessoryRules` | 22 | D | 64 | 0 |
| [818](../static/src/components/configurador/configurador.js#L818) | `(anónima)` | 1 | A | 1 | 1 |
| [844](../static/src/components/configurador/configurador.js#L844) | `_recalculateAccessoriesTotal` | 4 | A | 10 | 0 |
| [859](../static/src/components/configurador/configurador.js#L859) | `get selectedAccessoriesList` | 1 | A | 5 | 0 |
| [861](../static/src/components/configurador/configurador.js#L861) | `(anónima)` | 1 | A | 1 | 1 |
| [869](../static/src/components/configurador/configurador.js#L869) | `get selectedAttributesSummary` | 4 | A | 18 | 0 |
| [874](../static/src/components/configurador/configurador.js#L874) | `(anónima)` | 1 | A | 1 | 1 |
| [892](../static/src/components/configurador/configurador.js#L892) | `get activeDescription` | 3 | A | 6 | 0 |
| [900](../static/src/components/configurador/configurador.js#L900) | `toggleDescriptionCollapse` | 1 | A | 3 | 0 |
| [911](../static/src/components/configurador/configurador.js#L911) | `confirmConfiguration` | 8 | B | 44 | 0 |
| [933](../static/src/components/configurador/configurador.js#L933) | `(anónima)` | 1 | A | 1 | 1 |
| [964](../static/src/components/configurador/configurador.js#L964) | `closeAndReturn` | 2 | A | 13 | 0 |

</details>

<details><summary><code>static/src/js/cotizador_quote_form.js</code> — 6 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [27](../static/src/js/cotizador_quote_form.js#L27) | `willStart` | 1 | A | 3 | 0 |
| [34](../static/src/js/cotizador_quote_form.js#L34) | `start` | 2 | A | 7 | 0 |
| [46](../static/src/js/cotizador_quote_form.js#L46) | `pedirToken` | 1 | A | 4 | 0 |
| [52](../static/src/js/cotizador_quote_form.js#L52) | `ponerToken` | 1 | A | 3 | 0 |
| [62](../static/src/js/cotizador_quote_form.js#L62) | `alAbrir` | 2 | A | 6 | 0 |
| [73](../static/src/js/cotizador_quote_form.js#L73) | `alEnviar` | 3 | A | 6 | 0 |

</details>

<details><summary><code>static/src/js/cotizador_sequential_configurator.js</code> — 23 funciones, CCN máxima 43</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [25](../static/src/js/cotizador_sequential_configurator.js#L25) | `escapeHtml` | 3 | A | 9 | 1 |
| [45](../static/src/js/cotizador_sequential_configurator.js#L45) | `setup` | 15 | C | 51 | 0 |
| [100](../static/src/js/cotizador_sequential_configurator.js#L100) | `(anónima)` | 1 | A | 4 | 1 |
| [107](../static/src/js/cotizador_sequential_configurator.js#L107) | `(anónima)` | 2 | A | 6 | 1 |
| [123](../static/src/js/cotizador_sequential_configurator.js#L123) | `formatMoney` | 2 | A | 6 | 1 |
| [135](../static/src/js/cotizador_sequential_configurator.js#L135) | `getMatchingConfigs` | 2 | A | 7 | 1 |
| [140](../static/src/js/cotizador_sequential_configurator.js#L140) | `(anónima)` | 1 | A | 4 | 1 |
| [142](../static/src/js/cotizador_sequential_configurator.js#L142) | `(anónima)` | 1 | A | 1 | 1 |
| [153](../static/src/js/cotizador_sequential_configurator.js#L153) | `selectValue` | 2 | A | 12 | 4 |
| [172](../static/src/js/cotizador_sequential_configurator.js#L172) | `goToStep` | 2 | A | 10 | 1 |
| [184](../static/src/js/cotizador_sequential_configurator.js#L184) | `resetConfig` | 1 | A | 8 | 0 |
| [197](../static/src/js/cotizador_sequential_configurator.js#L197) | `render` | 43 | F | 182 | 0 |
| [257](../static/src/js/cotizador_sequential_configurator.js#L257) | `(anónima)` | 1 | A | 3 | 1 |
| [258](../static/src/js/cotizador_sequential_configurator.js#L258) | `(anónima)` | 1 | A | 4 | 0 |
| [329](../static/src/js/cotizador_sequential_configurator.js#L329) | `(anónima)` | 2 | A | 6 | 1 |
| [363](../static/src/js/cotizador_sequential_configurator.js#L363) | `(anónima)` | 1 | A | 3 | 1 |
| [364](../static/src/js/cotizador_sequential_configurator.js#L364) | `(anónima)` | 1 | A | 1 | 1 |
| [366](../static/src/js/cotizador_sequential_configurator.js#L366) | `(anónima)` | 1 | A | 1 | 1 |
| [369](../static/src/js/cotizador_sequential_configurator.js#L369) | `(anónima)` | 4 | A | 29 | 1 |
| [374](../static/src/js/cotizador_sequential_configurator.js#L374) | `(anónima)` | 1 | A | 1 | 1 |
| [375](../static/src/js/cotizador_sequential_configurator.js#L375) | `(anónima)` | 3 | A | 1 | 1 |
| [416](../static/src/js/cotizador_sequential_configurator.js#L416) | `(anónima)` | 1 | A | 3 | 1 |
| [417](../static/src/js/cotizador_sequential_configurator.js#L417) | `(anónima)` | 1 | A | 7 | 1 |

</details>

<details><summary><code>static/tests/tours/cotizador_tours.js</code> — 4 funciones, CCN máxima 1</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [21](../static/tests/tours/cotizador_tours.js#L21) | `steps` | 1 | A | 22 | 0 |
| [48](../static/tests/tours/cotizador_tours.js#L48) | `steps` | 1 | A | 8 | 0 |
| [60](../static/tests/tours/cotizador_tours.js#L60) | `steps` | 1 | A | 8 | 0 |
| [73](../static/tests/tours/cotizador_tours.js#L73) | `steps` | 1 | A | 10 | 0 |

</details>

<details><summary><code>tests/common.py</code> — 10 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [23](../tests/common.py#L23) | `find_config` | 1 | A | 4 | 3 |
| [36](../tests/common.py#L36) | `analyze_matrix` | 2 | A | 8 | 3 |
| [46](../tests/common.py#L46) | `import_matrix` | 1 | A | 5 | 3 |
| [56](../tests/common.py#L56) | `setUpClass` | 1 | A | 6 | 1 |
| [64](../tests/common.py#L64) | `_wizard` | 1 | A | 2 | 3 |
| [68](../tests/common.py#L68) | `_import` | 1 | A | 2 | 3 |
| [72](../tests/common.py#L72) | `_config` | 1 | A | 2 | 3 |
| [76](../tests/common.py#L76) | `_imported` | 1 | A | 2 | 2 |
| [79](../tests/common.py#L79) | `_order` | 1 | A | 2 | 2 |
| [82](../tests/common.py#L82) | `_lines` | 2 | A | 2 | 2 |

</details>

<details><summary><code>tests/propiedades.py</code> — 4 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [37](../tests/propiedades.py#L37) | `ajustes` | 2 | A | 11 | 2 |
| [57](../tests/propiedades.py#L57) | `deshacer` | 2 | A | 7 | 1 |
| [70](../tests/propiedades.py#L70) | `intentar` | 3 | A | 13 | 4 |
| [95](../tests/propiedades.py#L95) | `informar` | 2 | A | 3 | 2 |

</details>

<details><summary><code>tests/test_cascade_variants.py</code> — 19 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [17](../tests/test_cascade_variants.py#L17) | `setUpClass` | 1 | A | 6 | 1 |
| [25](../tests/test_cascade_variants.py#L25) | `_quote` | 2 | A | 5 | 2 |
| [33](../tests/test_cascade_variants.py#L33) | `_discount` | 1 | A | 3 | 3 |
| [40](../tests/test_cascade_variants.py#L40) | `test_discount_applies_to_net_and_vat_after` | 1 | A | 10 | 1 |
| [52](../tests/test_cascade_variants.py#L52) | `test_percentage_discounts_cascade_and_follow_the_lines` | 1 | A | 8 | 1 |
| [63](../tests/test_cascade_variants.py#L63) | `test_percentage_discount_covers_tax_groups_added_later` | 2 | A | 14 | 1 |
| [80](../tests/test_cascade_variants.py#L80) | `test_update_taxes_keeps_cotizador_taxes` | 1 | A | 7 | 1 |
| [89](../tests/test_cascade_variants.py#L89) | `test_new_lines_go_to_the_end_of_their_section` | 5 | A | 17 | 1 |
| [93](../tests/test_cascade_variants.py#L93) | `test_new_lines_go_to_the_end_of_their_section.usado` | 1 | A | 3 | 1 |
| [112](../tests/test_cascade_variants.py#L112) | `test_payment_plan_follows_the_lines_and_simulation_matches` | 2 | A | 14 | 1 |
| [128](../tests/test_cascade_variants.py#L128) | `test_recargo_suma_al_neto_y_lleva_iva` | 1 | A | 13 | 1 |
| [144](../tests/test_cascade_variants.py#L144) | `test_descuentos_y_recargos_en_cascada_por_orden_de_carga` | 1 | A | 10 | 1 |
| [157](../tests/test_cascade_variants.py#L157) | `test_recargo_desde_la_cotizacion` | 1 | A | 7 | 1 |
| [166](../tests/test_cascade_variants.py#L166) | `test_update_prices_keeps_special_lines` | 1 | A | 7 | 1 |
| [175](../tests/test_cascade_variants.py#L175) | `test_duplicate_keeps_discount_surcharge_and_used` | 4 | A | 12 | 1 |
| [189](../tests/test_cascade_variants.py#L189) | `test_accessory_keeps_matrix_price_when_quantity_changes` | 1 | A | 7 | 1 |
| [203](../tests/test_cascade_variants.py#L203) | `test_one_variant_per_configuration` | 2 | A | 16 | 1 |
| [222](../tests/test_cascade_variants.py#L222) | `test_incomplete_combination_is_an_error` | 1 | A | 5 | 1 |
| [229](../tests/test_cascade_variants.py#L229) | `test_teamcenter_id_is_confirmed_by_attributes` | 1 | A | 14 | 1 |

</details>

<details><summary><code>tests/test_config_sheet.py</code> — 17 funciones, CCN máxima 8</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [41](../tests/test_config_sheet.py#L41) | `analyze_grids` | 2 | A | 8 | 3 |
| [58](../tests/test_config_sheet.py#L58) | `_xlsx` | 8 | B | 17 | 4 |
| [89](../tests/test_config_sheet.py#L89) | `_analyze_grids` | 1 | A | 2 | 2 |
| [97](../tests/test_config_sheet.py#L97) | `_analyze_attachment` | 1 | A | 9 | 4 |
| [114](../tests/test_config_sheet.py#L114) | `test_config_sheet_rows` | 6 | B | 22 | 1 |
| [140](../tests/test_config_sheet.py#L140) | `test_display_text` | 3 | A | 8 | 1 |
| [151](../tests/test_config_sheet.py#L151) | `test_hidden_rows` | 3 | A | 15 | 1 |
| [171](../tests/test_config_sheet.py#L171) | `test_sheet_selection` | 2 | A | 8 | 1 |
| [182](../tests/test_config_sheet.py#L182) | `test_xlsx_requires_sheet_selection` | 1 | A | 9 | 1 |
| [193](../tests/test_config_sheet.py#L193) | `test_sheet_list_in_form` | 1 | A | 14 | 1 |
| [209](../tests/test_config_sheet.py#L209) | `test_import_from_grid` | 3 | A | 16 | 1 |
| [229](../tests/test_config_sheet.py#L229) | `test_errors_point_to_cells` | 2 | A | 7 | 1 |
| [238](../tests/test_config_sheet.py#L238) | `test_xlsx` | 1 | A | 10 | 1 |
| [250](../tests/test_config_sheet.py#L250) | `test_xlsx_formula_without_value` | 2 | A | 5 | 1 |
| [257](../tests/test_config_sheet.py#L257) | `test_rows_follow_their_base` | 1 | A | 9 | 1 |
| [274](../tests/test_config_sheet.py#L274) | `setUpClass` | 1 | A | 5 | 1 |
| [281](../tests/test_config_sheet.py#L281) | `test_config_sheet_adopts_configs` | 1 | A | 8 | 1 |

</details>

<details><summary><code>tests/test_configurator.py</code> — 16 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [12](../tests/test_configurator.py#L12) | `setUpClass` | 1 | A | 5 | 1 |
| [18](../tests/test_configurator.py#L18) | `test_offer_and_defaults` | 3 | A | 12 | 1 |
| [32](../tests/test_configurator.py#L32) | `test_confirm_sections_and_choice_rules` | 5 | A | 24 | 1 |
| [60](../tests/test_configurator.py#L60) | `test_choice_option_in_exclusion_group` | 1 | A | 11 | 1 |
| [75](../tests/test_configurator.py#L75) | `test_pricelist_applies_to_machine_and_accessories` | 5 | A | 13 | 1 |
| [92](../tests/test_configurator.py#L92) | `test_pricelist_percentage_is_not_applied_twice` | 1 | A | 10 | 1 |
| [104](../tests/test_configurator.py#L104) | `test_edit_replaces_the_machine_in_place` | 4 | A | 28 | 1 |
| [140](../tests/test_configurator.py#L140) | `test_edit_reports_what_is_no_longer_in_the_matrix` | 1 | A | 13 | 1 |
| [155](../tests/test_configurator.py#L155) | `test_price_cache_invalidated_on_write` | 1 | A | 5 | 1 |
| [161](../tests/test_configurator.py#L161) | `test_product_currency_and_tax_setting` | 3 | A | 13 | 1 |
| [176](../tests/test_configurator.py#L176) | `test_quotation_pricelist_applied_when_configuring` | 3 | A | 19 | 1 |
| [201](../tests/test_configurator.py#L201) | `test_subtotal_consistent_with_line_discount` | 1 | A | 5 | 1 |
| [207](../tests/test_configurator.py#L207) | `test_rule_constraint_on_manual_edit` | 1 | A | 8 | 1 |
| [217](../tests/test_configurator.py#L217) | `test_permissions` | 1 | A | 14 | 1 |
| [232](../tests/test_configurator.py#L232) | `test_lead_create_quotation` | 1 | A | 9 | 1 |
| [242](../tests/test_configurator.py#L242) | `test_payment_plan_does_not_touch_product_price` | 1 | A | 11 | 1 |

</details>

<details><summary><code>tests/test_documentacion.py</code> — 2 funciones, CCN máxima 1</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [12](../tests/test_documentacion.py#L12) | `test_codigo_documentado` | 1 | A | 3 | 1 |
| [17](../tests/test_documentacion.py#L17) | `test_referencia_actualizada` | 1 | A | 4 | 1 |

</details>

<details><summary><code>tests/test_externos_rpc.py</code> — 9 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [27](../tests/test_externos_rpc.py#L27) | `setUpClass` | 2 | A | 34 | 1 |
| [30](../tests/test_externos_rpc.py#L30) | `setUpClass.usuario` | 1 | A | 2 | 2 |
| [69](../tests/test_externos_rpc.py#L69) | `_rpc` | 1 | A | 3 | 5 |
| [73](../tests/test_externos_rpc.py#L73) | `_respuestas_de_busqueda` | 2 | A | 30 | 1 |
| [105](../tests/test_externos_rpc.py#L105) | `_apps` | 2 | A | 3 | 1 |
| [110](../tests/test_externos_rpc.py#L110) | `test_otro_concesionario_no_ve_nada` | 5 | A | 19 | 1 |
| [135](../tests/test_externos_rpc.py#L135) | `test_control_su_concesionario_si_lo_ve` | 4 | A | 9 | 1 |
| [146](../tests/test_externos_rpc.py#L146) | `test_control_el_personal_si_ve_lo_interno` | 3 | A | 6 | 1 |
| [154](../tests/test_externos_rpc.py#L154) | `test_menu_de_apps` | 3 | A | 20 | 1 |

</details>

<details><summary><code>tests/test_import_mirror.py</code> — 12 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [38](../tests/test_import_mirror.py#L38) | `setUpClass` | 1 | A | 4 | 1 |
| [44](../tests/test_import_mirror.py#L44) | `assertSummary` | 2 | A | 3 | 3 |
| [53](../tests/test_import_mirror.py#L53) | `test_analysis_details_every_change_without_writing` | 1 | A | 21 | 1 |
| [77](../tests/test_import_mirror.py#L77) | `test_import_leaves_the_machine_equal_to_the_csv` | 2 | A | 21 | 1 |
| [104](../tests/test_import_mirror.py#L104) | `test_unchanged_csv_changes_nothing` | 1 | A | 8 | 1 |
| [114](../tests/test_import_mirror.py#L114) | `test_price_change_keeps_accessory_lines` | 1 | A | 6 | 1 |
| [122](../tests/test_import_mirror.py#L122) | `test_duplicate_combination_is_rejected` | 1 | A | 6 | 1 |
| [130](../tests/test_import_mirror.py#L130) | `test_archived_accessory_is_restored` | 1 | A | 8 | 1 |
| [140](../tests/test_import_mirror.py#L140) | `test_machines_not_in_the_file_are_untouched` | 1 | A | 7 | 1 |
| [149](../tests/test_import_mirror.py#L149) | `test_unused_rules_are_deleted_and_shared_ones_kept` | 1 | A | 10 | 1 |
| [161](../tests/test_import_mirror.py#L161) | `test_attribute_no_longer_used_is_removed_from_the_machine` | 1 | A | 9 | 1 |
| [172](../tests/test_import_mirror.py#L172) | `test_rule_type_change_keeps_the_lines_in_the_rule` | 2 | A | 8 | 1 |

</details>

<details><summary><code>tests/test_importer.py</code> — 16 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [22](../tests/test_importer.py#L22) | `assertAnalysisError` | 1 | A | 6 | 4 |
| [29](../tests/test_importer.py#L29) | `test_parse_price` | 2 | A | 7 | 1 |
| [37](../tests/test_importer.py#L37) | `test_import_end_to_end` | 3 | A | 19 | 1 |
| [62](../tests/test_importer.py#L62) | `test_accessories_are_unique_per_model` | 1 | A | 12 | 1 |
| [77](../tests/test_importer.py#L77) | `test_price_currency_must_match` | 1 | A | 4 | 1 |
| [82](../tests/test_importer.py#L82) | `test_manager_without_settings_rights_can_import` | 1 | A | 9 | 1 |
| [98](../tests/test_importer.py#L98) | `test_reimport_uses_xmlids_not_names` | 3 | A | 18 | 1 |
| [119](../tests/test_importer.py#L119) | `test_format_errors` | 1 | A | 11 | 1 |
| [131](../tests/test_importer.py#L131) | `test_rule_coherence_errors` | 1 | A | 13 | 1 |
| [149](../tests/test_importer.py#L149) | `test_manual_rule_with_same_name_blocks_import` | 1 | A | 5 | 1 |
| [155](../tests/test_importer.py#L155) | `test_orphan_identifier_is_reused` | 1 | A | 14 | 1 |
| [172](../tests/test_importer.py#L172) | `test_reimport_replaces_lines_with_accessories_of_another_criterion` | 1 | A | 14 | 1 |
| [190](../tests/test_importer.py#L190) | `test_row_with_extra_columns_is_imported` | 1 | A | 5 | 1 |
| [197](../tests/test_importer.py#L197) | `test_repeated_header_is_an_error` | 1 | A | 4 | 1 |
| [203](../tests/test_importer.py#L203) | `test_identifier_collision_across_models_is_an_error` | 1 | A | 7 | 1 |
| [212](../tests/test_importer.py#L212) | `test_price_with_two_numbers_or_negative_is_invalid` | 2 | A | 4 | 1 |

</details>

<details><summary><code>tests/test_niveles_usuario.py</code> — 20 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [14](../tests/test_niveles_usuario.py#L14) | `setUpClass` | 1 | A | 25 | 1 |
| [19](../tests/test_niveles_usuario.py#L19) | `setUpClass.usuario` | 1 | A | 2 | 2 |
| [37](../tests/test_niveles_usuario.py#L37) | `setUpClass.cotizacion` | 1 | A | 3 | 2 |
| [46](../tests/test_niveles_usuario.py#L46) | `setUpClass.oportunidad` | 1 | A | 3 | 2 |
| [53](../tests/test_niveles_usuario.py#L53) | `_ve` | 1 | A | 2 | 3 |
| [57](../tests/test_niveles_usuario.py#L57) | `_empresas` | 1 | A | 5 | 1 |
| [64](../tests/test_niveles_usuario.py#L64) | `test_concesionario_es_la_empresa_del_equipo_del_vendedor` | 1 | A | 14 | 1 |
| [82](../tests/test_niveles_usuario.py#L82) | `test_vendedor_solo_lo_suyo` | 1 | A | 4 | 1 |
| [87](../tests/test_niveles_usuario.py#L87) | `test_lider_todo_su_concesionario` | 1 | A | 8 | 1 |
| [97](../tests/test_niveles_usuario.py#L97) | `test_supervisor_lee_su_zona_sin_editar` | 1 | A | 9 | 1 |
| [107](../tests/test_niveles_usuario.py#L107) | `test_supervisor_crea_y_asigna_a_un_concesionario` | 1 | A | 15 | 1 |
| [126](../tests/test_niveles_usuario.py#L126) | `test_cambio_de_concesionario_actualiza_la_oportunidad` | 1 | A | 9 | 1 |
| [136](../tests/test_niveles_usuario.py#L136) | `test_gerencia_ve_todo` | 1 | A | 3 | 1 |
| [142](../tests/test_niveles_usuario.py#L142) | `test_el_supervisor_es_un_dato_del_concesionario` | 1 | A | 16 | 1 |
| [162](../tests/test_niveles_usuario.py#L162) | `test_migracion_enlaza_los_equipos_con_su_empresa` | 1 | A | 19 | 1 |
| [186](../tests/test_niveles_usuario.py#L186) | `test_migracion_no_toca_equipos_internos_ni_en_uso` | 1 | A | 7 | 1 |
| [195](../tests/test_niveles_usuario.py#L195) | `test_el_equipo_no_muestra_lo_que_no_se_usa` | 3 | A | 11 | 1 |
| [208](../tests/test_niveles_usuario.py#L208) | `test_pantallas_y_menus_sin_lo_que_no_se_usa` | 4 | A | 28 | 1 |
| [213](../tests/test_niveles_usuario.py#L213) | `test_pantallas_y_menus_sin_lo_que_no_se_usa.vista` | 1 | A | 2 | 3 |
| [216](../tests/test_niveles_usuario.py#L216) | `test_pantallas_y_menus_sin_lo_que_no_se_usa.visibles` | 3 | A | 2 | 2 |

</details>

<details><summary><code>tests/test_nota_venta.py</code> — 12 funciones, CCN máxima 3</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [18](../tests/test_nota_venta.py#L18) | `setUpClass` | 1 | A | 11 | 1 |
| [31](../tests/test_nota_venta.py#L31) | `_cotizacion` | 1 | A | 5 | 2 |
| [39](../tests/test_nota_venta.py#L39) | `_pedido` | 1 | A | 4 | 2 |
| [46](../tests/test_nota_venta.py#L46) | `test_se_completa_con_el_pedido_confirmado` | 3 | A | 9 | 1 |
| [56](../tests/test_nota_venta.py#L56) | `test_calculo_en_cascada` | 1 | A | 28 | 1 |
| [89](../tests/test_nota_venta.py#L89) | `test_plan_de_pago_en_el_pedido_confirmado` | 1 | A | 16 | 1 |
| [108](../tests/test_nota_venta.py#L108) | `test_imprimir_exige_plan_y_bonificacion` | 1 | A | 14 | 1 |
| [124](../tests/test_nota_venta.py#L124) | `test_formato_porcentaje` | 2 | A | 3 | 1 |
| [128](../tests/test_nota_venta.py#L128) | `test_muestra_los_porcentajes` | 1 | A | 21 | 1 |
| [152](../tests/test_nota_venta.py#L152) | `test_los_externos_no_ven_ni_escriben_la_nota_de_venta` | 1 | A | 16 | 1 |
| [169](../tests/test_nota_venta.py#L169) | `test_factura_de_comision` | 1 | A | 35 | 1 |
| [211](../tests/test_nota_venta.py#L211) | `test_anexo_tecnico_por_plantilla` | 1 | A | 27 | 1 |

</details>

<details><summary><code>tests/test_pantalla_cotizacion.py</code> — 10 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [30](../tests/test_pantalla_cotizacion.py#L30) | `setUpClass` | 1 | A | 8 | 1 |
| [39](../tests/test_pantalla_cotizacion.py#L39) | `test_orden_de_la_cabecera` | 5 | A | 14 | 1 |
| [60](../tests/test_pantalla_cotizacion.py#L60) | `test_controles_de_lineas` | 4 | A | 7 | 1 |
| [69](../tests/test_pantalla_cotizacion.py#L69) | `_firma` | 1 | A | 3 | 3 |
| [73](../tests/test_pantalla_cotizacion.py#L73) | `test_firma_del_cliente_desde_el_menu_de_acciones` | 1 | A | 11 | 1 |
| [85](../tests/test_pantalla_cotizacion.py#L85) | `test_firma_del_cliente_solo_en_cotizaciones_habilitadas_por_el_vendedor` | 2 | A | 9 | 1 |
| [96](../tests/test_pantalla_cotizacion.py#L96) | `test_columna_cantidad_solo_si_alguna_linea_no_va_de_a_uno` | 1 | A | 8 | 1 |
| [105](../tests/test_pantalla_cotizacion.py#L105) | `test_planes_a_imprimir_arrancan_vacios` | 2 | A | 13 | 1 |
| [121](../tests/test_pantalla_cotizacion.py#L121) | `test_buscar_mas_planes_agrupados_por_plantilla` | 1 | A | 15 | 1 |
| [140](../tests/test_pantalla_cotizacion.py#L140) | `test_otra_informacion_solo_para_administradores` | 3 | A | 10 | 1 |

</details>

<details><summary><code>tests/test_prop_configurador.py</code> — 8 funciones, CCN máxima 32</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [29](../tests/test_prop_configurador.py#L29) | `matrices` | 4 | A | 18 | 1 |
| [51](../tests/test_prop_configurador.py#L51) | `_reparar` | 32 | E | 25 | 1 |
| [79](../tests/test_prop_configurador.py#L79) | `_csv` | 5 | A | 7 | 1 |
| [89](../tests/test_prop_configurador.py#L89) | `_miembros` | 4 | A | 2 | 2 |
| [94](../tests/test_prop_configurador.py#L94) | `_coherente` | 23 | D | 21 | 1 |
| [126](../tests/test_prop_configurador.py#L126) | `_valida` | 14 | C | 13 | 2 |
| [151](../tests/test_prop_configurador.py#L151) | `test_reglas_de_accesorios` | 1 | A | 12 | 1 |
| [159](../tests/test_prop_configurador.py#L159) | `test_reglas_de_accesorios.propiedad` | 19 | C | 42 | 2 |

</details>

<details><summary><code>tests/test_prop_cotizacion.py</code> — 29 funciones, CCN máxima 13</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [34](../tests/test_prop_cotizacion.py#L34) | `_es_ajuste` | 4 | A | 2 | 1 |
| [38](../tests/test_prop_cotizacion.py#L38) | `_referencia` | 6 | B | 13 | 1 |
| [61](../tests/test_prop_cotizacion.py#L61) | `_maquina_de_estados` | 1 | A | 58 | 2 |
| [71](../tests/test_prop_cotizacion.py#L71) | `_maquina_de_estados.__init__` | 1 | A | 5 | 1 |
| [77](../tests/test_prop_cotizacion.py#L77) | `_maquina_de_estados.teardown` | 1 | A | 3 | 1 |
| [82](../tests/test_prop_cotizacion.py#L82) | `_maquina_de_estados.order` | 1 | A | 2 | 1 |
| [85](../tests/test_prop_cotizacion.py#L85) | `_maquina_de_estados._hacer` | 1 | A | 3 | 3 |
| [89](../tests/test_prop_cotizacion.py#L89) | `_maquina_de_estados._foto_de_ajustes` | 2 | A | 2 | 1 |
| [92](../tests/test_prop_cotizacion.py#L92) | `_maquina_de_estados._productos` | 2 | A | 2 | 1 |
| [96](../tests/test_prop_cotizacion.py#L96) | `_maquina_de_estados.cotizacion_con_una_maquina` | 1 | A | 5 | 1 |
| [102](../tests/test_prop_cotizacion.py#L102) | `_maquina_de_estados.es_cotizacion` | 1 | A | 2 | 1 |
| [109](../tests/test_prop_cotizacion.py#L109) | `_maquina_de_estados.agregar_maquina` | 2 | A | 4 | 2 |
| [117](../tests/test_prop_cotizacion.py#L117) | `_maquina_de_estados.agregar_producto` | 1 | A | 4 | 4 |
| [124](../tests/test_prop_cotizacion.py#L124) | `_maquina_de_estados.cambiar_linea` | 4 | A | 10 | 6 |
| [137](../tests/test_prop_cotizacion.py#L137) | `_maquina_de_estados.borrar_producto` | 2 | A | 5 | 2 |
| [147](../tests/test_prop_cotizacion.py#L147) | `_maquina_de_estados.agregar_ajuste` | 7 | B | 13 | 5 |
| [164](../tests/test_prop_cotizacion.py#L164) | `_maquina_de_estados.borrar_ajuste` | 3 | A | 6 | 2 |
| [172](../tests/test_prop_cotizacion.py#L172) | `_maquina_de_estados.elegir_o_quitar_plan` | 5 | A | 13 | 2 |
| [188](../tests/test_prop_cotizacion.py#L188) | `_maquina_de_estados.agregar_usado` | 1 | A | 4 | 2 |
| [195](../tests/test_prop_cotizacion.py#L195) | `_maquina_de_estados.actualizar` | 2 | A | 3 | 2 |
| [201](../tests/test_prop_cotizacion.py#L201) | `_maquina_de_estados.confirmar` | 2 | A | 3 | 1 |
| [208](../tests/test_prop_cotizacion.py#L208) | `_maquina_de_estados.una_linea_por_alicuota` | 13 | C | 17 | 1 |
| [228](../tests/test_prop_cotizacion.py#L228) | `_maquina_de_estados.importes_en_cascada` | 4 | A | 5 | 1 |
| [236](../tests/test_prop_cotizacion.py#L236) | `_maquina_de_estados.montos_fijos_quietos` | 3 | A | 6 | 1 |
| [245](../tests/test_prop_cotizacion.py#L245) | `_maquina_de_estados.un_solo_plan` | 3 | A | 4 | 1 |
| [252](../tests/test_prop_cotizacion.py#L252) | `_maquina_de_estados.confirmado_quieto` | 4 | A | 4 | 1 |
| [259](../tests/test_prop_cotizacion.py#L259) | `_maquina_de_estados.oportunidad_al_dia` | 7 | B | 19 | 1 |
| [288](../tests/test_prop_cotizacion.py#L288) | `setUpClass` | 2 | A | 17 | 1 |
| [306](../tests/test_prop_cotizacion.py#L306) | `test_cotizacion_en_secuencias_al_azar` | 2 | A | 12 | 1 |

</details>

<details><summary><code>tests/test_prop_nota_venta.py</code> — 23 funciones, CCN máxima 11</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [34](../tests/test_prop_nota_venta.py#L34) | `_referencia` | 11 | C | 21 | 1 |
| [66](../tests/test_prop_nota_venta.py#L66) | `_maquina_de_estados` | 1 | A | 39 | 2 |
| [75](../tests/test_prop_nota_venta.py#L75) | `_maquina_de_estados.__init__` | 1 | A | 3 | 1 |
| [79](../tests/test_prop_nota_venta.py#L79) | `_maquina_de_estados.teardown` | 1 | A | 3 | 1 |
| [83](../tests/test_prop_nota_venta.py#L83) | `_maquina_de_estados._como` | 2 | A | 3 | 3 |
| [87](../tests/test_prop_nota_venta.py#L87) | `_maquina_de_estados._hacer` | 3 | A | 5 | 5 |
| [95](../tests/test_prop_nota_venta.py#L95) | `_maquina_de_estados.pedido_confirmado` | 1 | A | 6 | 1 |
| [105](../tests/test_prop_nota_venta.py#L105) | `_maquina_de_estados.elegir_bonificacion` | 3 | A | 4 | 3 |
| [112](../tests/test_prop_nota_venta.py#L112) | `_maquina_de_estados.agregar_ajuste` | 2 | A | 5 | 7 |
| [120](../tests/test_prop_nota_venta.py#L120) | `_maquina_de_estados.editar_ajuste` | 2 | A | 5 | 6 |
| [127](../tests/test_prop_nota_venta.py#L127) | `_maquina_de_estados.borrar_ajuste` | 2 | A | 4 | 3 |
| [133](../tests/test_prop_nota_venta.py#L133) | `_maquina_de_estados.elegir_o_quitar_plan` | 3 | A | 7 | 2 |
| [142](../tests/test_prop_nota_venta.py#L142) | `_maquina_de_estados.reordenar_montos_fijos` | 5 | A | 12 | 1 |
| [157](../tests/test_prop_nota_venta.py#L157) | `_maquina_de_estados.cambiar_porcentaje_de_bonificacion` | 1 | A | 3 | 3 |
| [162](../tests/test_prop_nota_venta.py#L162) | `_maquina_de_estados.reconfirmar_con_otro_precio` | 1 | A | 3 | 2 |
| [164](../tests/test_prop_nota_venta.py#L164) | `_maquina_de_estados._maquina_de_estados.reconfirmar_con_otro_precio.operacion` | 1 | A | 7 | 0 |
| [176](../tests/test_prop_nota_venta.py#L176) | `_maquina_de_estados.cargar_monto_a_facturar` | 3 | A | 6 | 3 |
| [184](../tests/test_prop_nota_venta.py#L184) | `_maquina_de_estados.crear_pedido_con_nota_de_venta` | 7 | B | 11 | 4 |
| [200](../tests/test_prop_nota_venta.py#L200) | `_maquina_de_estados.importes_de_referencia` | 4 | A | 12 | 1 |
| [215](../tests/test_prop_nota_venta.py#L215) | `_maquina_de_estados.comision_nunca_negativa` | 4 | A | 5 | 1 |
| [223](../tests/test_prop_nota_venta.py#L223) | `_maquina_de_estados.el_concesionario_no_ve_el_desglose` | 4 | A | 16 | 1 |
| [249](../tests/test_prop_nota_venta.py#L249) | `setUpClass` | 3 | A | 19 | 1 |
| [271](../tests/test_prop_nota_venta.py#L271) | `test_nota_de_venta_en_secuencias_al_azar` | 3 | A | 15 | 1 |

</details>

<details><summary><code>tests/test_prop_visibilidad.py</code> — 25 funciones, CCN máxima 15</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [40](../tests/test_prop_visibilidad.py#L40) | `_maquina_de_estados` | 1 | A | 47 | 2 |
| [50](../tests/test_prop_visibilidad.py#L50) | `_maquina_de_estados.ve` | 1 | A | 2 | 2 |
| [59](../tests/test_prop_visibilidad.py#L59) | `_maquina_de_estados.__init__` | 1 | A | 3 | 1 |
| [63](../tests/test_prop_visibilidad.py#L63) | `_maquina_de_estados.teardown` | 1 | A | 3 | 1 |
| [67](../tests/test_prop_visibilidad.py#L67) | `_maquina_de_estados._todos` | 1 | A | 4 | 1 |
| [72](../tests/test_prop_visibilidad.py#L72) | `_maquina_de_estados._hacer` | 15 | C | 26 | 5 |
| [108](../tests/test_prop_visibilidad.py#L108) | `_maquina_de_estados._puede_escribir` | 2 | A | 6 | 3 |
| [116](../tests/test_prop_visibilidad.py#L116) | `_maquina_de_estados.clientes_iniciales` | 1 | A | 2 | 1 |
| [122](../tests/test_prop_visibilidad.py#L122) | `_maquina_de_estados.crear_cliente` | 2 | A | 4 | 3 |
| [127](../tests/test_prop_visibilidad.py#L127) | `_maquina_de_estados._padre_visible` | 3 | A | 3 | 5 |
| [134](../tests/test_prop_visibilidad.py#L134) | `_maquina_de_estados.crear_contacto` | 2 | A | 6 | 3 |
| [142](../tests/test_prop_visibilidad.py#L142) | `_maquina_de_estados.colgar_contacto` | 4 | A | 6 | 4 |
| [150](../tests/test_prop_visibilidad.py#L150) | `_maquina_de_estados.compartir_cliente` | 1 | A | 3 | 3 |
| [157](../tests/test_prop_visibilidad.py#L157) | `_maquina_de_estados.cotizar` | 2 | A | 4 | 3 |
| [164](../tests/test_prop_visibilidad.py#L164) | `_maquina_de_estados.cambiar_contacto` | 1 | A | 2 | 5 |
| [168](../tests/test_prop_visibilidad.py#L168) | `_maquina_de_estados.cambiar_equipo` | 1 | A | 3 | 4 |
| [173](../tests/test_prop_visibilidad.py#L173) | `_maquina_de_estados.cambiar_vendedor` | 1 | A | 3 | 4 |
| [178](../tests/test_prop_visibilidad.py#L178) | `_maquina_de_estados.crear_oportunidad` | 2 | A | 4 | 3 |
| [184](../tests/test_prop_visibilidad.py#L184) | `_maquina_de_estados.enlazar_oportunidad` | 1 | A | 3 | 4 |
| [191](../tests/test_prop_visibilidad.py#L191) | `_maquina_de_estados.cotizaciones_por_rol` | 5 | A | 14 | 1 |
| [208](../tests/test_prop_visibilidad.py#L208) | `_maquina_de_estados.contactos_de_lo_que_ve` | 5 | A | 11 | 1 |
| [222](../tests/test_prop_visibilidad.py#L222) | `_maquina_de_estados.concesionario_del_equipo` | 2 | A | 4 | 1 |
| [237](../tests/test_prop_visibilidad.py#L237) | `setUpClass` | 3 | A | 31 | 1 |
| [242](../tests/test_prop_visibilidad.py#L242) | `setUpClass.usuario` | 1 | A | 2 | 2 |
| [274](../tests/test_prop_visibilidad.py#L274) | `test_visibilidad_en_secuencias_al_azar` | 4 | A | 13 | 1 |

</details>

<details><summary><code>tests/test_public_quote.py</code> — 13 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [17](../tests/test_public_quote.py#L17) | `setUpClass` | 1 | A | 9 | 1 |
| [27](../tests/test_public_quote.py#L27) | `setUp` | 1 | A | 3 | 1 |
| [31](../tests/test_public_quote.py#L31) | `_token` | 1 | A | 3 | 2 |
| [35](../tests/test_public_quote.py#L35) | `_post` | 1 | A | 11 | 2 |
| [47](../tests/test_public_quote.py#L47) | `test_anonymous_request_creates_only_a_lead` | 1 | A | 16 | 1 |
| [67](../tests/test_public_quote.py#L67) | `test_form_token_required` | 2 | A | 5 | 1 |
| [73](../tests/test_public_quote.py#L73) | `test_machine_requires_its_configuration` | 2 | A | 4 | 1 |
| [78](../tests/test_public_quote.py#L78) | `test_unpublished_product_is_rejected` | 1 | A | 6 | 1 |
| [85](../tests/test_public_quote.py#L85) | `test_malformed_fields_do_not_crash` | 1 | A | 4 | 1 |
| [91](../tests/test_public_quote.py#L91) | `test_logged_in_customer_gets_quotation` | 1 | A | 10 | 1 |
| [103](../tests/test_public_quote.py#L103) | `test_quote_only_blocks_checkout` | 2 | A | 6 | 1 |
| [110](../tests/test_public_quote.py#L110) | `test_thank_you_page` | 1 | A | 4 | 1 |
| [115](../tests/test_public_quote.py#L115) | `test_quote_only_mode_blocks_payment` | 2 | A | 11 | 1 |

</details>

<details><summary><code>tests/test_reporte_cotizacion.py</code> — 13 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [15](../tests/test_reporte_cotizacion.py#L15) | `setUpClass` | 1 | A | 9 | 1 |
| [25](../tests/test_reporte_cotizacion.py#L25) | `_cotizacion` | 3 | A | 6 | 3 |
| [32](../tests/test_reporte_cotizacion.py#L32) | `_pdf` | 1 | A | 4 | 2 |
| [38](../tests/test_reporte_cotizacion.py#L38) | `_tabla` | 1 | A | 2 | 2 |
| [41](../tests/test_reporte_cotizacion.py#L41) | `test_sin_columna_cantidad_si_todo_va_de_a_uno` | 4 | A | 9 | 1 |
| [51](../tests/test_reporte_cotizacion.py#L51) | `test_cantidad_solo_en_las_lineas_que_no_van_de_a_uno` | 4 | A | 14 | 1 |
| [67](../tests/test_reporte_cotizacion.py#L67) | `test_concesionario_es_la_empresa_del_equipo` | 1 | A | 12 | 1 |
| [83](../tests/test_reporte_cotizacion.py#L83) | `test_tarjeta_del_celular_muestra_cantidad_solo_si_no_va_de_a_uno` | 1 | A | 4 | 1 |
| [94](../tests/test_reporte_cotizacion.py#L94) | `setUpClass` | 1 | A | 5 | 1 |
| [100](../tests/test_reporte_cotizacion.py#L100) | `_tabla` | 3 | A | 8 | 2 |
| [109](../tests/test_reporte_cotizacion.py#L109) | `assertSeccionesAlineadas` | 2 | A | 4 | 2 |
| [115](../tests/test_reporte_cotizacion.py#L115) | `test_sin_columna_cantidad_si_todo_va_de_a_uno` | 1 | A | 5 | 1 |
| [121](../tests/test_reporte_cotizacion.py#L121) | `test_cantidad_solo_en_las_lineas_que_no_van_de_a_uno` | 4 | A | 6 | 1 |

</details>

<details><summary><code>tests/test_review_fixes.py</code> — 13 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [18](../tests/test_review_fixes.py#L18) | `__init__` | 1 | A | 2 | 2 |
| [22](../tests/test_review_fixes.py#L22) | `read` | 1 | A | 2 | 1 |
| [26](../tests/test_review_fixes.py#L26) | `__enter__` | 1 | A | 2 | 1 |
| [30](../tests/test_review_fixes.py#L30) | `__exit__` | 1 | A | 2 | 2 |
| [39](../tests/test_review_fixes.py#L39) | `test_api_error_is_never_no_debt` | 2 | A | 7 | 1 |
| [48](../tests/test_review_fixes.py#L48) | `test_404_means_no_records` | 1 | A | 6 | 1 |
| [56](../tests/test_review_fixes.py#L56) | `test_alert_for_the_form_widget` | 2 | A | 18 | 1 |
| [77](../tests/test_review_fixes.py#L77) | `test_debts_are_parsed_in_pesos` | 1 | A | 18 | 1 |
| [103](../tests/test_review_fixes.py#L103) | `setUpClass` | 1 | A | 5 | 1 |
| [110](../tests/test_review_fixes.py#L110) | `test_expected_revenue_in_company_currency` | 1 | A | 17 | 1 |
| [130](../tests/test_review_fixes.py#L130) | `test_engineering_codes_are_applied_with_parameters` | 1 | A | 8 | 1 |
| [140](../tests/test_review_fixes.py#L140) | `test_missing_qty_attribute_is_a_clear_error` | 1 | A | 6 | 1 |
| [148](../tests/test_review_fixes.py#L148) | `test_renaming_a_quantity_value_warns` | 2 | A | 7 | 1 |

</details>

<details><summary><code>tests/test_revision_53.py</code> — 11 funciones, CCN máxima 4</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [17](../tests/test_revision_53.py#L17) | `setUpClass` | 1 | A | 19 | 1 |
| [27](../tests/test_revision_53.py#L27) | `setUpClass.usuario` | 1 | A | 2 | 2 |
| [40](../tests/test_revision_53.py#L40) | `_cotizacion` | 1 | A | 5 | 2 |
| [48](../tests/test_revision_53.py#L48) | `test_externo_no_lee_contactos_ajenos_por_las_direcciones` | 2 | A | 10 | 1 |
| [60](../tests/test_revision_53.py#L60) | `test_externo_no_crea_pedidos_con_la_nota_de_venta` | 1 | A | 9 | 1 |
| [71](../tests/test_revision_53.py#L71) | `test_comision_negativa_al_reconfirmar_o_cambiar_la_bonificacion` | 1 | A | 13 | 1 |
| [87](../tests/test_revision_53.py#L87) | `test_supervisor_no_modifica_oportunidades_que_solo_lee` | 1 | A | 9 | 1 |
| [98](../tests/test_revision_53.py#L98) | `test_externo_no_manda_la_cotizacion_a_otro_concesionario` | 1 | A | 8 | 1 |
| [110](../tests/test_revision_53.py#L110) | `test_habilitante_de_un_grupo_no_habilita_otro` | 1 | A | 10 | 1 |
| [122](../tests/test_revision_53.py#L122) | `test_grupo_exento_una_sola_linea` | 4 | A | 10 | 1 |
| [134](../tests/test_revision_53.py#L134) | `test_ingreso_esperado_al_elegir_el_plan_confirmado` | 1 | A | 9 | 1 |

</details>

<details><summary><code>tests/test_teamcenter.py</code> — 19 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [25](../tests/test_teamcenter.py#L25) | `setUpClass` | 1 | A | 6 | 1 |
| [33](../tests/test_teamcenter.py#L33) | `_wizard` | 1 | A | 2 | 2 |
| [38](../tests/test_teamcenter.py#L38) | `_template_rows` | 5 | A | 6 | 2 |
| [50](../tests/test_teamcenter.py#L50) | `_fill_codes` | 2 | A | 8 | 3 |
| [65](../tests/test_teamcenter.py#L65) | `_upload` | 3 | A | 13 | 4 |
| [85](../tests/test_teamcenter.py#L85) | `_expected_rows` | 3 | A | 5 | 1 |
| [92](../tests/test_teamcenter.py#L92) | `test_excel_template_has_one_row_per_variant` | 1 | A | 8 | 1 |
| [102](../tests/test_teamcenter.py#L102) | `test_csv_template_without_openpyxl` | 1 | A | 9 | 1 |
| [113](../tests/test_teamcenter.py#L113) | `test_template_shows_current_code` | 2 | A | 7 | 1 |
| [122](../tests/test_teamcenter.py#L122) | `test_template_columns_follow_attribute_order` | 1 | A | 6 | 1 |
| [130](../tests/test_teamcenter.py#L130) | `test_model_without_attributes_is_an_error` | 1 | A | 7 | 1 |
| [139](../tests/test_teamcenter.py#L139) | `_round_trip` | 2 | A | 18 | 2 |
| [162](../tests/test_teamcenter.py#L162) | `test_round_trip_excel` | 1 | A | 2 | 1 |
| [166](../tests/test_teamcenter.py#L166) | `test_round_trip_csv` | 1 | A | 2 | 1 |
| [170](../tests/test_teamcenter.py#L170) | `test_regenerated_template_shows_applied_codes` | 2 | A | 6 | 1 |
| [178](../tests/test_teamcenter.py#L178) | `test_partial_file_and_unknown_rows` | 1 | A | 13 | 1 |
| [193](../tests/test_teamcenter.py#L193) | `test_id_of_another_variant_is_not_trusted` | 1 | A | 9 | 1 |
| [204](../tests/test_teamcenter.py#L204) | `test_back_to_upload_discards_simulation` | 2 | A | 10 | 1 |
| [216](../tests/test_teamcenter.py#L216) | `test_file_without_code_column_is_an_error` | 1 | A | 5 | 1 |

</details>

<details><summary><code>tests/test_tours.py</code> — 5 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [14](../tests/test_tours.py#L14) | `setUpClass` | 1 | A | 5 | 1 |
| [20](../tests/test_tours.py#L20) | `test_configurator_tour` | 1 | A | 5 | 1 |
| [26](../tests/test_tours.py#L26) | `test_editar_tour` | 2 | A | 9 | 1 |
| [36](../tests/test_tours.py#L36) | `test_bcra_alerta_tour` | 1 | A | 9 | 1 |
| [46](../tests/test_tours.py#L46) | `test_website_quote_tour` | 1 | A | 5 | 1 |

</details>

<details><summary><code>tests/test_validacion_al_guardar.py</code> — 12 funciones, CCN máxima 2</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [15](../tests/test_validacion_al_guardar.py#L15) | `setUpClass` | 2 | A | 6 | 1 |
| [22](../tests/test_validacion_al_guardar.py#L22) | `_cotizacion` | 2 | A | 5 | 2 |
| [29](../tests/test_validacion_al_guardar.py#L29) | `_linea` | 1 | A | 2 | 3 |
| [32](../tests/test_validacion_al_guardar.py#L32) | `test_reemplazar_la_opcion_desde_el_formulario` | 1 | A | 6 | 1 |
| [42](../tests/test_validacion_al_guardar.py#L42) | `test_borrar_la_opcion_de_un_grupo_de_opcion_unica` | 1 | A | 6 | 1 |
| [50](../tests/test_validacion_al_guardar.py#L50) | `test_cambiar_el_producto_de_un_accesorio` | 1 | A | 10 | 1 |
| [51](../tests/test_validacion_al_guardar.py#L51) | `test_cambiar_el_producto_de_un_accesorio.cotizacion` | 1 | A | 2 | 0 |
| [64](../tests/test_validacion_al_guardar.py#L64) | `test_cambiar_la_variante_de_la_maquina` | 1 | A | 6 | 1 |
| [73](../tests/test_validacion_al_guardar.py#L73) | `test_accesorios_sin_maquina` | 1 | A | 4 | 1 |
| [79](../tests/test_validacion_al_guardar.py#L79) | `test_varias_maquinas_por_cotizacion` | 1 | A | 6 | 1 |
| [88](../tests/test_validacion_al_guardar.py#L88) | `test_duplicar_una_cotizacion` | 1 | A | 4 | 1 |
| [93](../tests/test_validacion_al_guardar.py#L93) | `test_cotizacion_sin_maquinas_y_pedido_confirmado` | 1 | A | 7 | 1 |

</details>

<details><summary><code>tests/test_visibilidad_externos.py</code> — 24 funciones, CCN máxima 5</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [15](../tests/test_visibilidad_externos.py#L15) | `setUpClass` | 1 | A | 15 | 1 |
| [19](../tests/test_visibilidad_externos.py#L19) | `setUpClass.usuario` | 1 | A | 2 | 2 |
| [35](../tests/test_visibilidad_externos.py#L35) | `_ve` | 1 | A | 2 | 3 |
| [40](../tests/test_visibilidad_externos.py#L40) | `test_externos_por_dominio_del_correo` | 2 | A | 10 | 1 |
| [52](../tests/test_visibilidad_externos.py#L52) | `test_entran_al_menu_de_apps` | 5 | A | 14 | 1 |
| [70](../tests/test_visibilidad_externos.py#L70) | `test_quitar_el_grupo_a_mano_se_respeta` | 1 | A | 6 | 1 |
| [78](../tests/test_visibilidad_externos.py#L78) | `test_portal_que_pasa_a_interno` | 1 | A | 6 | 1 |
| [87](../tests/test_visibilidad_externos.py#L87) | `test_la_base_de_crucianelli_no_la_ven_los_externos` | 2 | A | 4 | 1 |
| [92](../tests/test_visibilidad_externos.py#L92) | `test_el_cliente_que_carga_un_externo_es_de_su_concesionario` | 1 | A | 10 | 1 |
| [104](../tests/test_visibilidad_externos.py#L104) | `test_ve_al_personal_y_a_la_empresa` | 1 | A | 4 | 1 |
| [110](../tests/test_visibilidad_externos.py#L110) | `test_un_externo_no_se_queda_con_clientes_ajenos` | 1 | A | 10 | 1 |
| [123](../tests/test_visibilidad_externos.py#L123) | `test_un_externo_no_se_queda_con_clientes_ajenos_por_la_oportunidad` | 1 | A | 11 | 1 |
| [136](../tests/test_visibilidad_externos.py#L136) | `test_un_externo_no_se_queda_con_oportunidades_ajenas` | 1 | A | 15 | 1 |
| [153](../tests/test_visibilidad_externos.py#L153) | `test_un_externo_no_cambia_los_concesionarios` | 1 | A | 7 | 1 |
| [161](../tests/test_visibilidad_externos.py#L161) | `test_una_cotizacion_de_crucianelli_comparte_el_cliente_con_su_concesionario` | 1 | A | 7 | 1 |
| [169](../tests/test_visibilidad_externos.py#L169) | `test_el_externo_abre_su_cotizacion` | 1 | A | 10 | 1 |
| [182](../tests/test_visibilidad_externos.py#L182) | `test_cuit_repetido_en_su_concesionario` | 1 | A | 11 | 1 |
| [195](../tests/test_visibilidad_externos.py#L195) | `test_cuit_de_otro_concesionario_o_de_crucianelli_no_se_avisa` | 2 | A | 8 | 1 |
| [206](../tests/test_visibilidad_externos.py#L206) | `test_formulario_de_alta_reducido` | 3 | A | 9 | 1 |
| [207](../tests/test_visibilidad_externos.py#L207) | `test_formulario_de_alta_reducido.campos` | 3 | A | 3 | 1 |
| [221](../tests/test_visibilidad_externos.py#L221) | `test_analisis_de_ventas_por_cuit` | 2 | A | 10 | 1 |
| [235](../tests/test_visibilidad_externos.py#L235) | `test_cuentas_bancarias` | 2 | A | 4 | 1 |
| [240](../tests/test_visibilidad_externos.py#L240) | `test_sin_vendedor_solo_de_su_concesionario` | 1 | A | 14 | 1 |
| [260](../tests/test_visibilidad_externos.py#L260) | `test_migracion_datos_anteriores` | 1 | A | 9 | 1 |

</details>

<details><summary><code>tools/complejidad.py</code> — 11 funciones, CCN máxima 8</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [45](../tools/complejidad.py#L45) | `rango` | 4 | A | 5 | 1 |
| [57](../tools/complejidad.py#L57) | `analizar` | 8 | B | 25 | 0 |
| [90](../tools/complejidad.py#L90) | `_enlace` | 1 | A | 2 | 1 |
| [99](../tools/complejidad.py#L99) | `_resumen` | 7 | B | 10 | 1 |
| [117](../tools/complejidad.py#L117) | `_tabla_areas` | 8 | B | 12 | 1 |
| [136](../tools/complejidad.py#L136) | `_tabla_atencion` | 4 | A | 9 | 1 |
| [152](../tools/complejidad.py#L152) | `_por_archivo` | 2 | A | 5 | 1 |
| [164](../tools/complejidad.py#L164) | `_tabla_archivos` | 2 | A | 9 | 1 |
| [180](../tools/complejidad.py#L180) | `_tabla_funciones` | 3 | A | 13 | 1 |
| [200](../tools/complejidad.py#L200) | `generar` | 2 | A | 3 | 1 |
| [210](../tools/complejidad.py#L210) | `escribir` | 3 | A | 7 | 0 |

</details>

<details><summary><code>tools/documentacion.py</code> — 21 funciones, CCN máxima 25</summary>

| Línea | Función | CCN | Rango | Líneas de código | Parámetros |
|--:|---|--:|:-:|--:|--:|
| [48](../tools/documentacion.py#L48) | `_archivos` | 5 | A | 6 | 2 |
| [62](../tools/documentacion.py#L62) | `_devuelve_valor` | 7 | B | 11 | 1 |
| [80](../tools/documentacion.py#L80) | `_faltantes_funcion_py` | 10 | B | 14 | 2 |
| [102](../tools/documentacion.py#L102) | `faltantes_python` | 9 | B | 16 | 0 |
| [136](../tools/documentacion.py#L136) | `_nombres_parametros_js` | 3 | A | 7 | 1 |
| [150](../tools/documentacion.py#L150) | `faltantes_js` | 25 | D | 31 | 0 |
| [190](../tools/documentacion.py#L190) | `faltantes` | 1 | A | 2 | 0 |
| [202](../tools/documentacion.py#L202) | `generar` | 10 | B | 33 | 1 |
| [242](../tools/documentacion.py#L242) | `escribir` | 1 | A | 3 | 1 |
| [252](../tools/documentacion.py#L252) | `_celda` | 2 | A | 2 | 1 |
| [261](../tools/documentacion.py#L261) | `_campos_propios` | 4 | A | 3 | 1 |
| [271](../tools/documentacion.py#L271) | `_diagrama` | 7 | B | 14 | 1 |
| [277](../tools/documentacion.py#L277) | `_diagrama.nodo` | 1 | A | 2 | 1 |
| [299](../tools/documentacion.py#L299) | `_detalle` | 13 | C | 18 | 1 |
| [324](../tools/documentacion.py#L324) | `_tabla_campos` | 5 | A | 7 | 1 |
| [338](../tools/documentacion.py#L338) | `_metodos_publicos` | 8 | B | 9 | 1 |
| [354](../tools/documentacion.py#L354) | `_llamadores` | 9 | B | 15 | 1 |
| [376](../tools/documentacion.py#L376) | `_llamadas_codigo` | 4 | A | 5 | 1 |
| [389](../tools/documentacion.py#L389) | `_puntos_de_entrada` | 4 | A | 8 | 2 |
| [405](../tools/documentacion.py#L405) | `_matriz_acceso` | 6 | B | 9 | 1 |
| [421](../tools/documentacion.py#L421) | `_parametros` | 4 | A | 9 | 1 |

</details>

<!-- complejidad:fin -->

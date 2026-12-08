# Pendientes y problemas conocidos

Lo que se sabe que falta o que requiere una decisión. Al resolver un punto, quitarlo de esta lista (y
agregar su test). Incluye lo que dejaron abierto las revisiones de código de octubre y de diciembre de 2026.

Gravedad: **alta** = puede dar un resultado equivocado sin aviso; **media** = error en un caso
plausible o regla del proyecto incumplida; **baja** = detalle o mejora.

## Errores conocidos

| # | Gravedad | Tema | Detalle | Propuesta |
|---|---|---|---|---|
| 1 | media | Nombres y valores escritos en el código | **Teamcenter**: al cruzar por valores de atributo traduce con una tabla fija (`alias_map`: `0.52` → `52.5`, `PRECISION` → `NEUMATICO`…) y busca la columna del código por palabras sueltas (`CODIGO`, `COD`). La tabla solo conoce los valores del archivo para el que se escribió: un valor nuevo o escrito distinto no cruza, y un alias equivocado cruza con la variante que no es. **Se mantiene** hasta que vuelva la plantilla ya enviada a Ingeniería. | Cuando vuelva la plantilla: cruzar solo por `ID_Odoo` confirmado y la columna exacta, sin tabla de alias. |
| 14 | media | Variantes de máquinas grandes | Al final de cada importación, y al tocar una configuración a mano, Odoo recorre todas las combinaciones posibles de los valores de la máquina y las filtra. Con muchos atributos de muchos valores puede no terminar. Sin medir. | Armar las combinaciones desde las configuraciones. |

## Resueltos en diciembre de 2026

- Editar una máquina ya configurada (issue #32): *Configurar* abre la máquina de la cotización y la reemplaza
  en su lugar. En la tienda no se eligen opcionales, por decisión: se agregan al editar la configuración.

De la revisión de código de diciembre:

- Seguridad: un concesionario externo podía poner por RPC, en una cotización con máquina, un cliente que
  no ve: la sincronización con el CRM (con sudo) lo compartía con su concesionario antes del control. Lo
  mismo con la oportunidad de otro concesionario, que quedaba a su nombre. Ahora se controla la lectura
  del cliente y de la oportunidad antes de escribir ([`tests/test_visibilidad_externos.py`](../tests/test_visibilidad_externos.py)).
- Cascada: un descuento, recargo o plan en porcentaje no alcanzaba a los productos de otra alícuota
  agregados después. Ahora cada ajuste mantiene una línea por grupo de impuestos
  (`sale.order.line.cotizador_ajuste`, [`tests/test_cascade_variants.py`](../tests/test_cascade_variants.py)).
- Con *Descuentos* activado en Ventas, el porcentaje de la lista de precios se aplicaba dos veces a las
  líneas del configurador ([`tests/test_configurator.py`](../tests/test_configurator.py)).
- Importador: una regla que cambiaba de tipo con el mismo nombre (`Grupo:e` → `Grupo:u`) dejaba las
  líneas sin regla hasta la importación siguiente ([`tests/test_import_mirror.py`](../tests/test_import_mirror.py)). Una fila con campos
  de más rompía *Importar* ([`tests/test_importer.py`](../tests/test_importer.py)). Renombrar en Odoo un atributo de cantidad hacía
  fallar las importaciones siguientes.
- La sección del plan de pago sola (sin su línea) ya no cuenta como plan. El ingreso esperado de la
  oportunidad no queda negativo cuando los usados cubren el total.
- Tienda: un campo mal formado ya no da error 500; la solicitud de un producto con variantes lleva la
  variante elegida. Configurador del vendedor: un doble clic en *Añadir a la Cotización* ya no agrega la
  máquina dos veces.

Lo que la revisión había dejado pendiente (antes #7 a #19, salvo el #14):

- *Actualizar impuestos* y el cambio de variante ya no recalculan desde el producto los impuestos que
  fija el cotizador: descuentos, recargos, plan, usados y las líneas con *Impuesto de Maquinaria*.
- Configurador del vendedor: una respuesta que llega tarde (otra máquina u otra configuración ya
  elegida) se descarta; si falla la carga, no queda una máquina a medio configurar. Las reglas se
  repiten hasta estabilizarse. Los estilos usan las variables de Odoo (antes `--bs-*`, que no existen).
- Tienda: límite por hora también para los usuarios del portal; el token del formulario se renueva si
  la página lleva más de una hora abierta.
- Importador: error por columnas repetidas y por identificadores que chocan entre máquinas o atributos;
  la vista previa muestra los accesorios que cambian de cantidad por atributo o de moneda; un precio con
  dos números o negativo es inválido; en la planilla, solo la celda `ESTANDAR` exacta es el tipo; un
  libro se rechaza por fórmulas sin calcular solo si ninguna tiene valor; un accesorio no puede estar dos
  veces en una configuración; un atributo que no crea variantes no cuenta para la combinación.
- Las líneas nuevas de usado, descuento y recargo van al final de su sección. La cascada de descuentos y
  recargos sigue el orden de carga, no el lugar en pantalla.
- Portal: el aviso de solicitud recibida ya no deja el nombre del modelo vacío.

De los pendientes anteriores:

- Tienda: una solicitud armada a mano podía pedir cotización de un producto no publicado. Ahora se
  rechaza ([`tests/test_public_quote.py`](../tests/test_public_quote.py)).
- Tienda: el configurador agregaba "cm" o "Líneas" según el nombre del atributo y mostraba "PP" como
  "Precision Planting (PP)". Ahora muestra el nombre del valor tal cual está en Odoo.
- Alerta BCRA al elegir cliente: hacía dos consultas HTTP (hasta 8 s cada una) con el formulario
  bloqueado. Ahora la consulta corre en segundo plano y el aviso aparece arriba de la cotización
  ([`tests/test_review_fixes.py`](../tests/test_review_fixes.py), [`tests/test_tours.py`](../tests/test_tours.py)).
- Cantidad del valor de atributo: renombrar un valor (`16 Líneas` → `18 Líneas`) dejaba *Cantidad
  (Cotizador)* en el número viejo sin avisar. Ahora el formulario avisa al renombrar.

## Resueltos en noviembre de 2026

- Importaciones grandes: la restricción de combinación única era cuadrática (una búsqueda por
  configuración contra todas las de su modelo) y re-importar reescribía todas las configuraciones y sus
  líneas aunque no cambiaran. Ahora es una sola consulta SQL y solo se escribe lo que cambió. Con una
  máquina de 800 configuraciones (CSV de 1,7 MB): primera importación 48 s → 21 s, re-importar sin
  cambios 106 s → 26 s, con todos los precios cambiados 108 s → 35 s.
- Quitar combinaciones por CSV: el importador deja cada máquina del archivo igual al CSV (borra las
  configuraciones que faltan, archiva los accesorios, ajusta los valores de atributo y borra las reglas
  sin uso), muestra el detalle antes de importar y lo deja en el chatter de cada máquina
  ([`tests/test_import_mirror.py`](../tests/test_import_mirror.py)).

## Resueltos en la revisión de octubre de 2026

Para referencia (cada uno tiene su test en [`tests/test_review_fixes.py`](../tests/test_review_fixes.py), [`tests/test_cascade_variants.py`](../tests/test_cascade_variants.py)
o [`tests/test_public_quote.py`](../tests/test_public_quote.py)):

- Cascada: los descuentos se calculaban sobre el total con IVA y sus líneas no llevaban impuestos. Ahora
  descuentos y plan de pago van sobre el neto (una línea por grupo de impuestos) y el IVA se calcula
  después.
- Plan de pago: su importe quedaba viejo al cambiar las líneas y no se veía en la cascada. Ahora se
  recalcula solo y tiene su renglón; la hoja de planes del PDF usa el mismo cálculo.
- *Actualizar precios* ponía en 0 descuentos, usados y planes; cambiar la cantidad de un accesorio lo
  llevaba al precio de venta del producto. Ahora la línea guarda su precio de matriz.
- Importador: un atributo borrado dejaba identificadores de sus valores sin registro y la importación
  siguiente fallaba con "duplicate key … ir_model_data_module_name_uniq_index"; re-importar sobre
  configuraciones con accesorios compartidos (versión anterior) fallaba con "pertenece al modelo
  'ninguno'".
- Variantes: se creaban al cotizar (atributos dinámicos), y una plantilla de Teamcenter podía mezclar ids
  de variantes y de configuraciones. Ahora hay una variante por configuración, creada con la matriz, y el
  `ID_Odoo` se confirma con los valores de atributo.

- BCRA: un error de la API se mostraba como "sin deudas"; la conexión no verificaba el certificado TLS.
- CRM: el ingreso esperado se copiaba en la moneda de la cotización sin convertir y desde cualquier
  cotización guardada (no la última).
- Modo "Solo cotización": el express checkout y la creación de la transacción de pago seguían abiertos.
- Teamcenter: los códigos se escribían con SQL armado como texto.
- Un accesorio por cantidad cuya categoría cambió de atributo rompía el configurador con un error interno.
- Código muerto: tres métodos de impresión sin uso (el menú *Imprimir* usa un reporte por modo), código
  comentado del asistente de planes y de sus vistas, y anotaciones `@odoo-module` innecesarias.

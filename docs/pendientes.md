# Pendientes y problemas conocidos

Lo que se sabe que falta o que requiere una decisión. Al resolver un punto, quitarlo de esta lista (y
agregar su test). Incluye lo que dejaron abierto las revisiones de código de octubre y de diciembre de 2026.

Gravedad: **alta** = puede dar un resultado equivocado sin aviso; **media** = error en un caso
plausible o regla del proyecto incumplida; **baja** = detalle o mejora.

## Errores conocidos

| # | Gravedad | Tema | Detalle | Propuesta |
|---|---|---|---|---|
| 1 | media | Nombres y valores escritos en el código | **Teamcenter**: al cruzar por valores de atributo traduce con una tabla fija (`alias_map`: `0.52` → `52.5`, `PRECISION` → `NEUMATICO`…) y busca la columna del código por palabras sueltas (`CODIGO`, `COD`). La tabla solo conoce los valores del archivo para el que se escribió: un valor nuevo o escrito distinto no cruza, y un alias equivocado cruza con la variante que no es. **Se mantiene** hasta que vuelva la plantilla ya enviada a Ingeniería. | Cuando vuelva la plantilla: cruzar solo por `ID_Odoo` confirmado y la columna exacta, sin tabla de alias. |
| 7 | media | *Actualizar impuestos* | Al cambiar la posición fiscal, el botón de Odoo recalcula los impuestos de cada línea desde su producto: las líneas de descuento, recargo y plan quedan sin impuesto (el IVA se cobra sobre el neto sin descontar) y la máquina pierde el *Impuesto de Maquinaria*. | Que `_compute_tax_ids` no toque las líneas especiales ni las de precio de matriz, o les aplique la posición fiscal sobre sus impuestos actuales. |
| 8 | media | Configurador del vendedor: llamadas superpuestas | Elegir un modelo y enseguida otro, o un error al cargar la matriz o los accesorios, deja en pantalla datos de la selección anterior. El servidor rechaza los accesorios de otra configuración, pero si falla la primera carga de accesorios se puede agregar la máquina sin su equipamiento estándar. | Descartar las respuestas viejas (`KeepLast`), vaciar el estado antes de cargar y no dar por terminada la configuración si la carga falló. |
| 9 | media | Estilos del configurador del vendedor | `configurador.scss` usa variables `var(--bs-*)`, que Odoo no define: en el tema claro no se ve el número del paso activo ni la línea del árbol, y se pierden bordes y el resaltado del modelo elegido. | Usar las variables de Odoo (`--primary`, `--border-color`…) y comparar con capturas. |
| 10 | media | Solicitud web de usuarios logueados | Los límites por hora valen solo para anónimos y el token del formulario sirve varias veces durante 2 h: una cuenta del portal puede crear oportunidades y cotizaciones en cadena si no hay captcha. | Limitar también por usuario. |
| 11 | media | Importador: identificadores que chocan | Las partes del identificador se unen con `_`, que también sale de los espacios: el accesorio "Plus Kit" de "Gringa" y el "Kit" de "Gringa Plus" dan el mismo. El análisis no lo ve y la importación falla con un mensaje confuso. Igual entre atributo y valor. | Validar el identificador completo en el análisis. |
| 12 | media | Importador: encabezados repetidos | Dos columnas con el mismo nombre (un atributo o `Precio_Base` repetido) no dan error: se lee la última. | Rechazarlos en el análisis. |
| 13 | media | Planilla: fórmula con resultado vacío | Una fórmula que da `""` se informa como "sin valor calculado" y bloquea todo el libro. Falta confirmarlo con un archivo guardado por Excel. | Dar el error solo si ninguna fórmula del libro tiene valor. |
| 14 | media | Variantes de máquinas grandes | Al final de cada importación, y al tocar una configuración a mano, Odoo recorre todas las combinaciones posibles de los valores de la máquina y las filtra. Con muchos atributos de muchos valores puede no terminar. Sin medir. | Armar las combinaciones desde las configuraciones. |
| 15 | baja | Orden de las líneas especiales | Un segundo usado cargado después de un descuento queda debajo de la sección *Descuentos* (en pantalla y en el PDF). Los totales están bien. | Insertarlo al final de su sección. |
| 16 | baja | Configurador del vendedor: reglas en una pasada | Al deseleccionar un habilitante, un accesorio excluido por uno de sus dependientes sigue bloqueado hasta el próximo clic. | Aplicar primero las inclusiones y después las exclusiones. |
| 17 | baja | Tienda: formulario abierto más de 2 h | El token vence y el envío se rechaza como captcha, perdiendo lo escrito. | Renovar el token al abrir el formulario. |
| 18 | baja | Importador: detalles | La vista previa no muestra un cambio de `Calc_param` ni de moneda en accesorios que ya existen. En la planilla, una regla cuyo nombre contiene "estándar" se toma como tipo. `parse_price` junta todos los dígitos de la celda ("2 x 1500" → 21500). Una línea de accesorio duplicada a mano sobrevive a la importación. Un atributo que no es "Siempre" agregado a mano impide crear configuraciones. | — |
| 19 | baja | Portal y estilos | El aviso "Solicitud recibida" sale sin nombre para productos que no son máquina. Clases que no existen en el backend (`bg-opacity-10`, `border-dashed`, `transition`) y un `style` en línea en la ficha de la tienda. | — |

## Funcionalidad que falta

| # | Tema | Detalle |
|---|---|---|
| 6 | Accesorios en la tienda | La solicitud web incluye la máquina y su equipamiento estándar; los opcionales se agregan al armar la cotización desde el CRM. |

## Resueltos en diciembre de 2026

De la revisión de código de diciembre:

- Seguridad: un concesionario externo podía poner por RPC, en una cotización con máquina, un cliente que
  no ve: la sincronización con el CRM (con sudo) lo compartía con su concesionario antes del control. Lo
  mismo con la oportunidad de otro concesionario, que quedaba a su nombre. Ahora se controla la lectura
  del cliente y de la oportunidad antes de escribir (`tests/test_visibilidad_externos.py`).
- Cascada: un descuento, recargo o plan en porcentaje no alcanzaba a los productos de otra alícuota
  agregados después. Ahora cada ajuste mantiene una línea por grupo de impuestos
  (`sale.order.line.cotizador_ajuste`, `tests/test_cascade_variants.py`).
- Con *Descuentos* activado en Ventas, el porcentaje de la lista de precios se aplicaba dos veces a las
  líneas del configurador (`tests/test_configurator.py`).
- Importador: una regla que cambiaba de tipo con el mismo nombre (`Grupo:e` → `Grupo:u`) dejaba las
  líneas sin regla hasta la importación siguiente (`tests/test_import_mirror.py`). Una fila con campos
  de más rompía *Importar* (`tests/test_importer.py`). Renombrar en Odoo un atributo de cantidad hacía
  fallar las importaciones siguientes.
- La sección del plan de pago sola (sin su línea) ya no cuenta como plan. El ingreso esperado de la
  oportunidad no queda negativo cuando los usados cubren el total.
- Tienda: un campo mal formado ya no da error 500; la solicitud de un producto con variantes lleva la
  variante elegida. Configurador del vendedor: un doble clic en *Añadir a la Cotización* ya no agrega la
  máquina dos veces.

De los pendientes anteriores:

- Tienda: una solicitud armada a mano podía pedir cotización de un producto no publicado. Ahora se
  rechaza (`tests/test_public_quote.py`).
- Tienda: el configurador agregaba "cm" o "Líneas" según el nombre del atributo y mostraba "PP" como
  "Precision Planting (PP)". Ahora muestra el nombre del valor tal cual está en Odoo.
- Alerta BCRA al elegir cliente: hacía dos consultas HTTP (hasta 8 s cada una) con el formulario
  bloqueado. Ahora la consulta corre en segundo plano y el aviso aparece arriba de la cotización
  (`tests/test_review_fixes.py`, `tests/test_tours.py`).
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
  (`tests/test_import_mirror.py`).

## Resueltos en la revisión de octubre de 2026

Para referencia (cada uno tiene su test en `tests/test_review_fixes.py`, `tests/test_cascade_variants.py`
o `tests/test_public_quote.py`):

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

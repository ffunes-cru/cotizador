# Cotizar una máquina

Guía del vendedor: de la oportunidad a la cotización firmada.

## 1. Crear la cotización

Hay dos caminos:

- **Desde una oportunidad del CRM** que ya tiene una máquina elegida (por ejemplo, una solicitud de la tienda):
  botón **Crear Cotización**. La cotización nace con la máquina y su equipamiento estándar. Si la oportunidad
  todavía es un *lead* sin cliente, primero hay que convertirla con el botón estándar del CRM.
- **Desde cero**: *Ventas › Pedidos › Cotizaciones › Nuevo*, elegir el cliente y seguir con el paso 2.

**Cliente nuevo (concesionarios):** se carga desde el mismo campo *Cliente* (*Crear y editar…*). El formulario pide
solo razón social, CUIT, correo, teléfono, localidad y provincia. Si el concesionario ya tiene un cliente con ese
CUIT, Odoo avisa cuál es: hay que buscarlo y usar ese.

Quien lleva la cotización es el **Vendedor** (debajo del cliente, con el *Equipo de ventas*). Con él, Odoo completa solo el equipo de
ventas y, junto al cliente, el **Concesionario**: el líder de ese equipo. Quién ve y quién edita cada cotización
depende de esos campos ([Niveles de usuario](index.md#niveles-de-usuario)).

La pestaña *Otra información* (posición fiscal, fecha de entrega, referencia del cliente…) la ven solo los
administradores de Ventas.

## 2. Configurar el equipo

Botón **Configurar** (arriba a la derecha) o **Cotizar Equipo** (botón verde debajo de las líneas). Se abre el
configurador en tres pasos:

1. **Modelo**: la máquina.
2. **Configuración**: una opción de cada característica. Solo se ofrecen las combinaciones que existen en la
   matriz; si falta una, avisarle al administrador.
3. **Accesorios**: arrancan elegidos los del **equipamiento estándar**. Se agregan o quitan los demás:
   - en un grupo de **opción única** (botones de radio) siempre va uno; elegir otro reemplaza al estándar y se
     ve la diferencia de precio;
   - un accesorio **bloqueado** muestra el motivo: es excluyente con otro ya elegido, o requiere uno que no
     está elegido;
   - los accesorios **por cantidad** muestran cuántas unidades van (por ejemplo, un sensor por línea).

El resumen de la derecha muestra el total. **Añadir a la Cotización** carga las líneas en tres secciones:
*Máquina*, *Equipamiento* (estándar y opciones únicas) y *Accesorios*.

- Los precios son los de la matriz, en la moneda de la *Lista de Precios de Cotizaciones*. Si la cotización
  estaba vacía, pasa sola a esa lista.
- **Configurar otra vez agrega otra máquina**, no reemplaza la anterior. Para cambiar la configuración, borrar
  las líneas de la máquina anterior (sus tres secciones) y volver a configurar.

### Editar una máquina ya configurada

Si la cotización ya tiene una máquina, **Configurar** la abre con lo que se eligió: se pueden cambiar accesorios,
características e incluso el modelo. **Guardar Cambios** la reemplaza en su lugar; descuentos, recargos, usados y
plan de pago quedan como estaban, y los que van en porcentaje se recalculan.

- Toda la máquina toma los **precios de hoy** (matriz y lista de precios), también lo que no se cambió. Un precio
  corregido a mano en sus líneas se pierde.
- Con **varias máquinas**, el primer paso muestra la lista para elegir cuál editar.
- **Agregar otra máquina**, arriba, deja de editar y suma una nueva.
- Si la matriz cambió desde que se cotizó, el configurador avisa qué accesorios ya no están o que hay que elegir
  las características de nuevo.
- Solo en cotizaciones en borrador o enviadas. Cada edición queda anotada en el historial de la cotización.

## 3. Descuentos, recargos, usados y plan de pago

Debajo de las líneas (botones verdes):

- **Añadir Descuento**: un **porcentaje** sobre el neto que dejan los descuentos anteriores (se aplican en
  cascada) o un **monto fijo** sin IVA. Se ve la base de cálculo y el descuento resultante antes de aplicarlo.
  Los descuentos en porcentaje se recalculan solos si después cambian las líneas.
- **Añadir Recargo**: lo mismo que el descuento, pero suma (por ejemplo, un flete o una entrega especial). Va en la
  sección *Recargos* y lleva IVA. Descuentos y recargos se aplican en el orden en que se cargan: un recargo de 5 %
  cargado después de un descuento de 10 % se calcula sobre el neto ya descontado.
- **Añadir Equipo Usado**: el equipo que el cliente entrega como parte de pago, con su descripción (marca,
  modelo, año, estado) y el monto acordado. Se resta al final, después del IVA.

Arriba a la derecha:

- **Planes de Pago**: lista las opciones de las plantillas con el **total simulado** de cada una. *Elegir
  Plan* aplica su recargo o descuento; *Limpiar Plan Seleccionado* lo quita. Va un plan por cotización.
- **Situación BCRA**: deudas y cheques rechazados del cliente según la Central de Deudores (necesita el CUIT
  del cliente). Al elegir un cliente con deudas o cheques rechazados aparece un aviso arriba de la
  cotización; la consulta corre en segundo plano, así que puede tardar unos segundos y se puede seguir
  trabajando. Con el botón, si la consulta falla se muestra el error, nunca "sin deudas".

### Cómo se calcula el total

| Renglón | Qué es |
|---|---|
| SUB TOTAL | Máquina, equipamiento, accesorios y otros productos, sin IVA. |
| Descuentos | Descuentos comerciales. |
| Recargos | Recargos comerciales. |
| Plan de Pago | Recargo (+) o descuento (−) del plan, sobre el neto con descuentos y recargos. |
| SUB TOTAL NETO | La base del IVA. |
| IVA | Calculado después de descuentos, recargos y plan. |
| TOTAL | SUB TOTAL NETO + IVA. |
| Medios de pago (Usados) | Los usados tomados como pago. |
| **SALDO A CANCELAR** | Lo que paga el cliente. |

Ejemplo: 100.000 de neto con un descuento del 6 % quedan 94.000; con IVA del 10,5 % (9.870) el total es
103.870.

## 4. Imprimir y enviar

En la pestaña **Condiciones y Planes de Pago**:

- **Planes de Pago a Imprimir**: qué planes van en la hoja de planes del PDF, cada uno con su saldo estimado.
  Arranca vacío: se tildan solo los que se quieren imprimir; *Buscar más…* los muestra agrupados por plantilla.
  Sin ninguno, el PDF va sin hoja de planes. El menú *Imprimir* tiene además la cotización con todos los planes
  del catálogo.
- **Condiciones Generales Constantes**: el texto del pie; viene de los ajustes y se puede cambiar en cada
  cotización.

*Imprimir* o *Enviar* generan el PDF; la cotización pasa a *Enviada*. Los botones de arriba van en este orden:
*Vista previa*, *Enviar*, *Imprimir*, *Generar Factura Proforma*, *Confirmar Pedido* y *Cancelar*.

La **Cantidad** de las líneas (en pantalla, en el celular, en el PDF y en el portal del cliente) aparece solo si
alguna línea lleva más de una unidad (por ejemplo, un sensor por línea), y solo en esas líneas.

## 5. Aceptación del cliente

El cliente ve la cotización en el portal (`/my`). Si la puede firmar depende del modo de la cotización
(misma pestaña, *Aceptación y Firma en el Portal Web*):

| Modo | Qué ve el cliente |
|---|---|
| **Habilitado por el Vendedor** (el habitual) | Una propuesta preliminar, sin botón de firma, hasta que el vendedor usa **Habilitar Firma del Cliente** en el menú de acciones (⚙, junto al número de la cotización). *Revocar Firma del Cliente*, en el mismo menú, lo vuelve atrás. |
| **Solo el Vendedor** | Nunca puede firmar: la venta la confirma el vendedor. |
| **Estándar Odoo** | Firma y pago según la configuración de Ventas. |

Al **confirmar** (el vendedor, o el cliente al firmar) la cotización pasa a pedido de venta y la oportunidad,
a ganada. Si el administrador activó *Plan de Pago Obligatorio*, no se puede confirmar sin plan.

## 6. Nota de Venta y anexo técnico

Con el pedido **confirmado** aparecen dos pestañas.

**Información Nota de Venta** (solo el personal de Crucianelli):

- **Condición de Pago**: el plan de pago del pedido. Si no se eligió en la cotización, *Elegir Plan de Pago*;
  *Quitar Plan* permite cambiarlo. Es el mismo plan de la cotización: su recargo o descuento se aplica al pedido.
- **Bonificación**: la que le corresponde al concesionario, de la lista que carga el administrador.
- **Descuentos y Recargos de la Operación**: en porcentaje o monto fijo, siempre sobre el precio de lista de la
  cotización.
- Abajo, el cálculo: precio de lista − bonificación ± descuentos y recargos = neto; IVA en la misma proporción;
  total, y total con el plan de pago.
- **Imprimir Nota de Venta**: pide que estén elegidos el plan de pago y la bonificación.

Es un cálculo aparte: **no cambia el pedido del cliente** ni aparece en su cotización o en el portal.

**Anexo Técnico**: los datos de la máquina y del tractor que se piden para ese modelo. Lo completa quien edita el
pedido y sale impreso con la Nota de Venta. Si el pedido se confirmó antes de que la máquina tuviera plantilla,
*Cargar Anexo Técnico* la toma.

## Problemas frecuentes

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| No aparece la combinación que pide el cliente | No está en la matriz. | Pedirle al administrador que la agregue a la planilla y la importe. |
| Un accesorio no se puede elegir | Es excluyente con otro elegido, o requiere uno que falta. | Leer el motivo en el configurador. |
| No deja guardar la cotización después de cambiar o borrar una línea | La máquina quedó con una combinación que la matriz no permite (dos accesorios excluyentes, un grupo de opción única sin opción o un accesorio de otra máquina). | Deshacer el cambio, o borrar la máquina con sus líneas y cotizarla de nuevo con **Cotizar Equipo**. |
| "Crear Cotización" no aparece o da error en una oportunidad | La oportunidad no tiene máquina, o es un lead sin cliente. | Convertir el lead y elegir el cliente. |
| La cotización quedó en pesos y la matriz está en dólares | Ya tenía productos cuando se configuró la máquina. | Cambiar la lista de precios a la de cotizaciones y usar *Actualizar precios*. |
| No se puede guardar un cambio en una configuración o un accesorio | El vendedor solo lee la matriz. | Lo cambia el administrador. |
| No se puede confirmar: falta el plan de pago | *Plan de Pago Obligatorio* está activo. | Elegir un plan en *Planes de Pago*. |

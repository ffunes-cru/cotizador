# Configurar una máquina

El configurador agrega a la cotización una máquina con su equipamiento y sus accesorios, a los precios de la
matriz. Lo usa el vendedor en cotizaciones en borrador o enviadas.

## Agregar una máquina

1. En la cotización, hacer clic en **Configurar**, arriba a la derecha, o en **Cotizar Equipo**, debajo de las
   líneas.
2. En el paso **Modelo**, elegir la máquina.
3. En el paso **Configuración**, elegir una opción de cada característica. Solo se ofrecen las combinaciones
   que existen en la matriz.
4. En el paso **Accesorios**, agregar o quitar accesorios. Arrancan elegidos los del equipamiento estándar.
5. Revisar el total en el resumen de la derecha.
6. Hacer clic en **Añadir a la Cotización**.

La cotización queda con tres secciones: la máquina, el equipamiento (estándar y opciones únicas) y los
accesorios.

:::{note}
Los precios son los de la matriz, en la moneda de la lista de precios de cotizaciones. Si la cotización estaba
vacía, pasa sola a esa lista.
:::

## Elegir accesorios

| Lo que se ve | Qué significa |
|---|---|
| Botones de radio | Grupo de opción única: siempre va uno. Elegir otro reemplaza al estándar y muestra la diferencia de precio. |
| Accesorio bloqueado | Es excluyente con otro ya elegido, o requiere uno que no está elegido. El configurador muestra el motivo. |
| Cantidad | Accesorio por cantidad: muestra cuántas unidades van, por ejemplo un sensor por línea. |

## Editar una máquina ya configurada

1. En una cotización que ya tiene una máquina, hacer clic en **Configurar**. Con varias máquinas, el primer
   paso muestra la lista: hacer clic en **Editar** en la que corresponda.
2. Cambiar accesorios, características o el modelo.
3. Hacer clic en **Guardar Cambios**.

La máquina se reemplaza en su lugar. Descuentos, recargos, usados y plan de pago quedan como estaban, y los que
van en porcentaje se recalculan. Cada edición queda anotada en el historial de la cotización.

:::{important}
Toda la máquina toma los precios de hoy, también lo que no se cambió. Un precio corregido a mano en sus líneas se
pierde.
:::

Si la matriz cambió desde que se cotizó, el configurador avisa qué accesorios ya no están o que hay que elegir
las características de nuevo.

## Agregar otra máquina a la misma cotización

1. Hacer clic en **Configurar**.
2. Hacer clic en **Agregar otra máquina**, arriba.
3. Seguir los pasos de [Agregar una máquina](#agregar-una-máquina).

## Cantidad de las líneas

La columna de cantidad aparece solo si alguna línea lleva más de una unidad, y solo en esas líneas. Vale para la
pantalla, el celular, el PDF y el portal del cliente.

:::{seealso}
[Resolver problemas al cotizar](problemas.md): combinaciones que no aparecen y cotizaciones que no se pueden
guardar.
:::

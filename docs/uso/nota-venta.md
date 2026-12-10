# Completar la Nota de Venta y el anexo técnico

Con el pedido confirmado aparecen dos pestañas: la de la Nota de Venta, que usa solo el personal de Crucianelli,
y la del anexo técnico, que completa quien edita el pedido.

:::{important}
La Nota de Venta es un cálculo aparte. No cambia el pedido del cliente ni aparece en su cotización o en el
portal.
:::

## Completar la Nota de Venta

1. En el pedido confirmado, abrir la pestaña **Información Nota de Venta**.
2. En **Condición de Pago**, revisar el plan de pago. Si no se eligió en la cotización, hacer clic en
   **Elegir Plan de Pago**. Para cambiarlo, hacer clic en **Quitar Plan** y elegir otro.
3. En **Bonificación**, elegir la que le corresponde al concesionario.
4. En **Descuentos y Recargos de la Operación**, agregar los que correspondan, en porcentaje o en monto fijo.
   El orden de la lista importa: cada porcentaje se calcula sobre el resultado del anterior. Para cambiarlo,
   arrastrar la fila.
5. Revisar el cálculo de abajo.
6. Hacer clic en **Imprimir Nota de Venta**.

El plan de pago es el mismo de la cotización: su recargo o descuento se aplica al pedido.

Junto al plan y a la bonificación se ve el porcentaje que aplican. La Nota de Venta impresa también muestra,
entre paréntesis, el porcentaje de cada descuento o recargo y el de la bonificación. Los de monto fijo muestran
solo el importe.

:::{note}
**Imprimir Nota de Venta** pide que estén elegidos el plan de pago y la bonificación.
:::

## Cómo se calcula

El cálculo va en cascada: cada renglón se aplica sobre el resultado del anterior.

| Renglón | Qué es |
|---|---|
| Precio de lista | El subtotal de productos de la cotización. |
| Descuentos y recargos | Primero los de porcentaje, en el orden de la lista; al final, los de monto fijo. |
| Plan de pago | El recargo o descuento del plan elegido. |
| Bonificación | La del concesionario. |
| Sub Total Costo Concesionario | El resultado, sin IVA. |
| IVA | El de los productos, en la misma proporción que el subtotal. |
| Total con IVA | Sub Total Costo Concesionario más IVA. |

La cotización que recibe el cliente no cambia: sigue mostrando los planes de pago como antes.

## Cargar el monto a facturar al cliente

La pestaña **Factura de Comisión** la completa el concesionario, con el pedido confirmado.

1. En el pedido confirmado, abrir la pestaña **Factura de Comisión**.
2. En **Monto a Facturar a Cliente**, cargar lo que se le factura al cliente.
3. Revisar la **Factura de Comisión**: es ese monto menos el **Costo Concesionario con IVA**.

:::{important}
La Factura de Comisión no puede ser negativa. Si el monto es menor que el costo con IVA, Odoo no deja guardar.
Tampoco deja cambiar después la bonificación, los descuentos o el plan de pago si la comisión quedaría negativa.
:::

El concesionario ve en esta pestaña su costo con IVA y la comisión, pero no el detalle de la Nota de Venta.

## Completar el anexo técnico

El anexo tiene los datos de la máquina y del tractor que se piden para ese modelo. Sale impreso con la Nota de
Venta.

1. En el pedido confirmado, abrir la pestaña **Anexo Técnico**.
2. Completar los datos.

Si el pedido se confirmó antes de que la máquina tuviera plantilla, la pestaña avisa que no hay anexo: hacer clic
en **Cargar Anexo Técnico** para tomarla.

:::{seealso}
[Cargar bonificaciones y anexos técnicos](../administracion/nota-venta.md)
:::

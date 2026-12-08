# Agregar descuentos, recargos y usados

Los descuentos y recargos comerciales y la toma de equipos usados se cargan con los botones que están debajo de
las líneas de la cotización. Lo hace el vendedor.

## Agregar un descuento

1. Hacer clic en **Añadir Descuento**.
2. En **Tipo de Cálculo**, elegir **Porcentaje (%)** o **Monto Fijo ($)**. El monto fijo va sin IVA.
3. Completar el valor. La ventana muestra la base de cálculo y el importe resultante.
4. Hacer clic en **Aplicar Descuento**.

Un descuento en porcentaje se calcula sobre el neto que dejan los descuentos y recargos anteriores, en cascada,
y se recalcula solo si después cambian las líneas. Uno de monto fijo no cambia.

## Agregar un recargo

Sirve, por ejemplo, para un flete o una entrega especial.

1. Hacer clic en **Añadir Recargo**.
2. Elegir el tipo de cálculo y completar el valor.
3. Hacer clic en **Aplicar Recargo**.

El recargo suma al neto y lleva IVA.

:::{note}
Descuentos y recargos se aplican en el orden en que se cargan. Un recargo de 5 % cargado después de un
descuento de 10 % se calcula sobre el neto ya descontado.
:::

## Tomar un equipo usado

1. Hacer clic en **Añadir Equipo Usado**.
2. En **Descripción del Equipo Usado**, escribir marca, modelo, año y estado.
3. Completar el monto acordado.
4. Hacer clic en **Añadir como Pago**.

El usado se resta al final, después del IVA.

## Cómo se calcula el total

| Renglón | Qué es |
|---|---|
| **SUB TOTAL** | Máquina, equipamiento, accesorios y otros productos, sin IVA. |
| **Descuentos** | Descuentos comerciales. |
| **Recargos** | Recargos comerciales. |
| **Plan de Pago** | Recargo o descuento del plan, sobre el neto con descuentos y recargos. |
| **SUB TOTAL NETO** | La base del IVA. |
| **IVA** | Calculado después de descuentos, recargos y plan. |
| **TOTAL** | Subtotal neto más IVA. |
| **Medios de pago (Usados)** | Los usados tomados como pago. |
| **SALDO A CANCELAR** | Lo que paga el cliente. |

Por ejemplo: 100.000 de neto con un descuento del 6 % quedan en 94.000. Con IVA del 10,5 % (9.870), el total es
103.870.

:::{seealso}
[Elegir un plan de pago](planes-pago.md)
:::

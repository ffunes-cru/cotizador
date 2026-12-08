# Habilitar la firma del cliente

El cliente ve la cotización en el portal. Si la puede aceptar y firmar depende del modo de aceptación de la
cotización, que maneja el vendedor.

## Ver el modo de la cotización

1. En la cotización, abrir la pestaña **Condiciones y Planes de Pago**.
2. Mirar el grupo **Aceptación y Firma en el Portal Web**.

| Modo | Qué ve el cliente |
|---|---|
| **Habilitado por el Vendedor** | Una propuesta preliminar, sin botón de firma, hasta que el vendedor habilita la firma. Es el habitual. |
| **Solo el Vendedor puede confirmar** | Nunca puede firmar: la venta la confirma el vendedor. |
| **Estándar Odoo** | Firma y pago según la configuración de Ventas. |

El modo con que nacen las cotizaciones lo define el administrador en los
[ajustes](../administracion/ajustes.md).

## Habilitar la firma

Vale para las cotizaciones en modo **Habilitado por el Vendedor**.

1. Abrir el menú de acciones (⚙), junto al número de la cotización.
2. Hacer clic en **Habilitar Firma del Cliente**.

Desde ese momento el cliente puede aceptar y firmar en el portal.

## Revocar la firma

1. Abrir el menú de acciones (⚙).
2. Hacer clic en **Revocar Firma del Cliente**.

## Qué pasa al confirmar

Cuando el vendedor hace clic en **Confirmar Pedido**, o el cliente firma, la cotización pasa a pedido de venta y
la oportunidad pasa a ganada.

:::{note}
Si el administrador activó **Plan de Pago Obligatorio**, no se puede confirmar sin
[plan de pago](planes-pago.md).
:::

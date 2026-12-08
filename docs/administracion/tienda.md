# Configurar la tienda

La tienda web recibe solicitudes de cotización de las máquinas publicadas. El Administrador del Configurador
elige cómo funciona y protege el formulario de solicitud desde **Ajustes ‣ Ventas**, bloque
**Cotizador de Sembradoras**.

## Elegir el modo de la tienda

1. En **Modo de la Tienda Online**, elegir una opción.
2. Guardar.

| Modo | Máquinas | Otros productos |
|---|---|---|
| **Solicitar Cotización** | Configurador y solicitud de cotización. | Solicitud de cotización. No hay carrito ni pago. |
| **Comercio Electrónico Estándar** | Configurador y solicitud de cotización. | Carrito normal, con pago online. |

El habitual es **Solicitar Cotización**: todo va al CRM.

## Proteger el formulario de solicitud

1. Configurar el captcha en los ajustes del sitio web. Si falta, el bloque
   **Protección del Formulario de Solicitud Web** lo avisa.
2. Completar los límites del mismo bloque.

| Límite | Qué controla |
|---|---|
| **Solicitudes web por IP (por hora)** | Solicitudes de visitantes sin sesión desde una misma dirección. Con 0 no hay límite. |
| **Solicitudes web por email/teléfono (por hora)** | Solicitudes con un mismo contacto. Con 0 no hay límite. |
| **Tiempo mínimo para completar el formulario (segundos)** | Descarta los envíos instantáneos, propios de un programa. |

:::{note}
Si todas las solicitudes reciben el aviso de esperar, el servidor no está viendo la dirección real de los
visitantes. Ver [Operación técnica](../operacion.md#problemas-comunes).
:::

:::{seealso}
[Atender una solicitud de la tienda](../uso/tienda.md)
:::

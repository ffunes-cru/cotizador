# Crear una cotización

Una cotización nace de una oportunidad del CRM que ya tiene una máquina elegida, o desde cero. La crea el
vendedor.

## Desde una oportunidad del CRM

Sirve para las oportunidades que ya tienen una máquina, por ejemplo una
[solicitud de la tienda](tienda.md).

1. Abrir la oportunidad en **CRM**.
2. Si todavía es un lead sin cliente, convertirlo con el botón estándar del CRM y elegir el cliente.
3. Hacer clic en **Crear Cotización**.

La cotización nace con la máquina y su equipamiento estándar, y queda vinculada a la oportunidad.

:::{note}
**Crear Cotización** aparece solo si la oportunidad tiene una máquina configurada y un cliente.
:::

## Desde cero

1. Entrar a **Ventas** y abrir la lista de **Cotizaciones** y hacer clic en **Nuevo**.
2. Elegir el cliente.
3. [Configurar la máquina](configurar.md).

Al guardar una cotización que tiene una máquina y no tiene oportunidad, se crea una oportunidad en el CRM con el
cliente, el vendedor y el ingreso esperado.

## Cargar un cliente nuevo

Para los concesionarios, el cliente se carga desde el mismo campo del cliente de la cotización.

1. Escribir el nombre en el campo del cliente y elegir la opción de crear y editar.
2. Completar razón social, CUIT, correo, teléfono, localidad y provincia.
3. Guardar.

Si el concesionario ya tiene un cliente con ese CUIT, Odoo avisa cuál es: buscarlo y usar ese.

## Quién lleva la cotización

Quien lleva la cotización es el **Vendedor**, debajo del cliente. Con él, Odoo completa solo el equipo de ventas
y el **Concesionario**, que es la empresa a la que pertenece ese equipo. De esos campos depende quién ve y quién edita la
cotización: ver [Niveles de usuario](niveles.md).

La pestaña de otra información (posición fiscal, fecha de entrega, referencia del cliente) la ven solo los
administradores de Ventas.

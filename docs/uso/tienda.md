# Atender una solicitud de la tienda

En la tienda web el cliente configura una máquina y pide cotización. La solicitud llega al CRM y la atiende el
vendedor.

## Qué hace el cliente

En la ficha de una máquina, el cliente la configura paso a paso, con una opción de cada característica. Solo
puede elegir combinaciones que existen en la matriz. Al completar los pasos se habilita
**Solicitar Cotización**, con un formulario de contacto: nombre, empresa, correo o teléfono, localidad y notas.

En la tienda no se eligen accesorios opcionales: la solicitud lleva el equipamiento estándar y el vendedor
agrega los demás al [editar la configuración](configurar.md#editar-una-máquina-ya-configurada).

## Atender la solicitud de un visitante

Un visitante sin sesión genera un lead en el CRM con la máquina pedida, el equipamiento estándar, sus datos y
las notas. No se crea contacto ni cotización.

1. Abrir el lead en **CRM**.
2. Convertirlo en oportunidad y elegir el cliente.
3. Hacer clic en **Crear Cotización**.
4. Completar la cotización: [accesorios](configurar.md), [descuentos](descuentos.md) y
   [plan de pago](planes-pago.md).

## Atender la solicitud de un cliente con usuario

Un cliente que inició sesión genera una oportunidad a su nombre y una cotización enviada, con la máquina y su
equipamiento estándar.

1. Abrir la cotización desde la oportunidad.
2. Completar accesorios, descuentos y plan de pago.
3. Si corresponde, [habilitar la firma](firma.md).

## Qué ve el cliente en el portal

En **Sus cotizaciones**, el cliente ve sus cotizaciones con el equipo configurado, los descuentos, el plan de
pago, los usados, el saldo a cancelar y las condiciones comerciales. Mientras no pueda firmar, ve la cotización
como una propuesta y la leyenda "La confirmación oficial es realizada por su asesor comercial".

:::{note}
El formulario tiene protecciones contra envíos automáticos. Un cliente que manda muchas solicitudes seguidas
puede recibir un aviso de que espere.
:::

:::{seealso}
[Configurar la tienda](../administracion/tienda.md): modo de la tienda y protección del formulario.
:::

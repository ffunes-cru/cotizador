# Operación técnica

Parámetros del sistema y problemas del servidor. La puesta en marcha, los ajustes y los menús, contados para el
administrador, están en [Administración](administracion/index.md). Los comandos están en
[Herramientas de desarrollo](herramientas.md).

## Parámetros del sistema

Los ajustes del cotizador ([Cambiar los ajustes](administracion/ajustes.md)) se guardan como parámetros del
sistema, también visibles en *Ajustes › Técnico › Parámetros del sistema*.

| Parámetro | Por defecto | Qué controla |
|---|---|---|
| `cotizador.ecommerce_mode` | `quote_only` | `quote_only`: la tienda solo recibe solicitudes de cotización (sin checkout ni pago). `ecommerce`: carrito estándar para los productos que no son máquinas. |
| `cotizador.portal_confirmation_mode` | `salesman_enables` | Modo de aceptación de cotizaciones en el portal (ver [Flujos](flujos.md#aceptación-en-el-portal)). |
| `cotizador.plan_pago_required` | desactivado | Exige plan de pago para confirmar. |
| `cotizador.modo_silencioso` | desactivado | *Modo Silencioso*: el configurador del vendedor no muestra el precio por unidad ("$ 10 c/u") de los accesorios que van por cantidad (p. ej. 16 sensores), solo su subtotal. |
| `cotizador.quote_rate_limit_ip` | 5 | Solicitudes anónimas por IP y por hora (0 = sin límite). |
| `cotizador.quote_rate_limit_contact` | 3 | Solicitudes anónimas por email o teléfono y por hora. |
| `cotizador.quote_min_seconds` | 3 | Segundos mínimos entre abrir la página y enviar el formulario. |
| `cotizador.dominios_internos` | `crucianelli.com` | Dominios de correo del personal, separados por coma. Un usuario interno con otro dominio queda como usuario externo (ver [Seguridad](seguridad.md#usuarios-externos-concesionarios)). |
| `product.dynamic_variant_limit` (de Odoo) | 1000 | Máximo de variantes que Odoo crea de una vez: tiene que ser mayor que la cantidad de configuraciones de la máquina más grande. |
| `cotizador.condiciones_generales_default` | ver `DEFAULT_CONDICIONES_GENERALES` | Texto de condiciones generales de las cotizaciones nuevas. |

## Problemas comunes

Los problemas de uso (monedas, listas de precios, mensajes del importador) están en las guías:
[Resolver problemas comunes](administracion/problemas.md) y [Resolver problemas al cotizar](uso/problemas.md).

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `no existe la columna ... cotizador_...` al arrancar | Código nuevo sobre una base sin actualizar. | Detener el servidor, `-u cotizador`, volver a arrancar. |
| El límite de solicitudes bloquea a todos | Odoo detrás de un proxy sin `--proxy-mode`. | Arrancar con `--proxy-mode`. |
| "The number of variants to generate is above allowed limit" al importar | La máquina tiene más de 1000 configuraciones (límite de Odoo para crear variantes de una vez). | Subir el parámetro `product.dynamic_variant_limit` y volver a importar. |
| "La máquina … no tiene variante para …" al cotizar | Atributos que no están en modo *Siempre* o una configuración incompleta. | Revisar el modo de los atributos y que la configuración tenga un valor de cada atributo. |
| Los tours aparecen como *skipped* | Falta Chrome o `websocket-client`. | Instalarlos. |
| La subida de una planilla falla con *413 Request Entity Too Large* | Límite del proxy delante de Odoo, no del módulo. | Ver [Formato de la planilla §9](importador.md#9-archivos-grandes). |

## Ver también

- [Despliegue](despliegue.md) · [Recetas](recetas.md) · [Pendientes](pendientes.md)

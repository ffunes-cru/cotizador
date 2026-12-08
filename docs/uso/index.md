# Introducción

El cotizador arma cotizaciones de sembradoras configurables. Esta guía explica cómo se usa día a día, sin
entrar en el código.

## Qué hace

Una máquina se elige por sus características (cantidad de líneas, distancia, tecnología) y no todas las
combinaciones existen. Las que existen, con su precio y sus accesorios, están en la matriz, que mantiene el
administrador a partir de la planilla de configuraciones.

```mermaid
flowchart LR
    P[Planilla de<br/>configuraciones] -- el administrador importa --> M[(Matriz)]
    M --> V[El vendedor cotiza<br/>en Ventas]
    M --> T[El cliente configura<br/>en la tienda web]
    T -- solicitud --> CRM[Oportunidad en el CRM]
    CRM --> V
    V --> C[Cotización: PDF y portal]
```

## Quién hace qué

| Rol | Qué hace | Guía |
|---|---|---|
| Vendedor | Cotiza con el configurador, agrega descuentos, usados y plan de pago, consulta el BCRA, imprime y envía. | [Crear una cotización](cotizacion-crear.md) |
| Administrador del Configurador | Todo lo del vendedor. Además mantiene la matriz, los planes de pago y los ajustes. | [Administración](../administracion/index.md) |
| Cliente | Configura una máquina en la tienda web y pide cotización. Ve sus cotizaciones en el portal y, si el vendedor lo habilita, las firma. | [Atender una solicitud de la tienda](tienda.md) |

El vendedor trabaja en **Ventas** y **CRM**. El administrador, en
**Ventas ‣ Configuración ‣ Configurador Sembradoras**. El vendedor solo lee la matriz: si un precio o una
combinación está mal, lo corrige el administrador.

Qué cotizaciones ve y edita cada vendedor depende de su nivel: ver [Niveles de usuario](niveles.md).

## Palabras que conviene conocer

| Término | Qué es |
|---|---|
| Máquina | El modelo que se vende, por ejemplo una sembradora. |
| Configuración | Una combinación válida de una máquina (por ejemplo, 16 líneas a 52 cm), con su precio. |
| Accesorio | Algo opcional que se agrega a la máquina. Cada máquina tiene sus propios accesorios. |
| Equipamiento estándar | Accesorios que vienen incluidos: arrancan elegidos. |
| Opción única | Grupo del que siempre va exactamente uno, por ejemplo el kit de siembra. Elegir otro reemplaza al estándar. |
| Excluyentes | Accesorios de los que se puede elegir como máximo uno, por ejemplo dos cuchillas distintas. |
| Requiere otro | Accesorio que solo se puede elegir si está elegido otro, por ejemplo el sensor necesita el monitor. |
| Por cantidad | Accesorio que se cotiza por unidad de una característica: un sensor por línea en una máquina de 16 líneas son 16 sensores. |
| Plan de pago | Forma de pago (canje, cheques, documentos, crédito bancario) con su recargo o descuento. |
| Toma de usado | Equipo usado que el cliente entrega como parte de pago. |

:::{seealso}
[Conceptos](../conceptos.md): el glosario completo, con un ejemplo de punta a punta.
:::

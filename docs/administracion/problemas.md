# Resolver problemas comunes

Problemas frecuentes del administrador y qué hacer en cada caso. Los del vendedor están en
[Resolver problemas al cotizar](../uso/problemas.md).

## Monedas y precios

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| Las cotizaciones salen en la moneda de la compañía y no en la de la matriz. | No hay **Lista de Precios de Cotizaciones**, o la cotización ya tenía productos. | Elegir la lista en los [ajustes](ajustes.md). En una cotización ya cargada, cambiar la lista y actualizar los precios. |
| No aparece una moneda para elegir. | Está inactiva. | Activarla y cargar su tasa. |

## Importación

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| El análisis dice que la planilla está en una moneda y la elegida es otra. | Moneda equivocada en el importador. | Elegir la moneda de la planilla en **Moneda de los Precios**. |
| Un accesorio "pertenece al modelo" de otra máquina. | Se usó el accesorio de otra máquina. | Cada máquina tiene sus accesorios: crear o importar el de esta. |
| "The number of variants to generate is above allowed limit". | La máquina tiene más de 1000 configuraciones. | Pedir que suban el límite de variantes. Ver [Operación técnica](../operacion.md#problemas-comunes). |
| Una máquina que no cambió muestra configuraciones que se borran. | La planilla no coincide con lo cargado. | No importar. Revisar [Formato de la planilla](../importador.md#7-identidad-de-los-registros-y-re-importación). |

## Tienda y consultas

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| Todas las solicitudes web reciben el aviso de esperar. | El servidor no ve la dirección real de los visitantes. | Es configuración del servidor. Ver [Operación técnica](../operacion.md#problemas-comunes). |
| La consulta al BCRA da error. | El servicio del BCRA no responde. | Reintentar más tarde. |

## Accesos

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| Un líder no ve las cotizaciones de un vendedor suyo. | La cotización no tiene ese concesionario, o el usuario no es el líder del equipo o no tiene el nivel. | Revisar el **Equipo de ventas** de la cotización y el [equipo de ventas](usuarios.md). |
| Un supervisor no ve un concesionario. | El equipo no lo tiene como **Supervisor de Zona**, o el usuario no tiene ese nivel. | Completar **Supervisor de Zona** en el [concesionario](usuarios.md#crear-un-concesionario), o en el equipo si es interno. |
| Un concesionario no encuentra un cliente que existe. | Es de la base de Crucianelli o de otro concesionario. | [Compartir el cliente](usuarios.md#compartir-un-cliente-con-un-concesionario). |
| Un empleado de Crucianelli ve solo algunos clientes. | Su usuario quedó marcado como externo. | Quitarle **Usuario externo (concesionario)**. Ver [Usuarios externos](usuarios.md#usuarios-externos). |
| El vendedor no ve el menú del configurador. | Los menús son del administrador. | Es lo esperado: el configurador se abre desde la cotización. |

# Configurar concesionarios y niveles

Cada concesionario es una empresa con su equipo de ventas, y cada usuario tiene un nivel que define qué cotizaciones y
oportunidades ve y edita. Los concesionarios los carga el **Administrador del Configurador**, que es también
administrador de concesionarios; los niveles los asigna un administrador de Odoo. Qué ve cada nivel está en
[Niveles de usuario](../uso/niveles.md).

## Crear un concesionario

1. Entrar a **Ventas ‣ Configuración ‣ Configurador Sembradoras ‣ Concesionarios** y crear la empresa del
   concesionario. Odoo arma su equipo de ventas. El mismo concesionario vale para posventa.
2. En **Supervisor de Zona**, elegir al supervisor de la zona del concesionario.
3. Abrir su **Equipo de Ventas** y, en el líder del equipo, elegir el usuario administrador del concesionario.
4. En los miembros, agregar a sus vendedores. Un usuario interno cuyo contacto depende de la empresa del
   concesionario queda solo de miembro.

Un equipo de ventas sin concesionario es un equipo interno: el supervisor se le carga en el mismo equipo.

En el equipo de un concesionario, **Supervisor de Zona** es el de la empresa: cambiarlo en uno lo cambia en el
otro.

### Cargar muchos concesionarios desde un Excel

1. Armar un Excel con una fila por concesionario y estas columnas:

   | Columna | Qué va |
   |---|---|
   | `Nombre` | El nombre del concesionario. |
   | `Es una empresa` | `Verdadero`. |
   | `Es Concesionario` | `Verdadero`. |
   | `Código de Cliente SAP` | Opcional. El número de cliente en SAP. |
   | `Supervisor de Zona` | Opcional. El nombre del usuario supervisor, tal cual figura en Odoo. |

2. Entrar a **Ventas ‣ Configuración ‣ Configurador Sembradoras ‣ Concesionarios**.
3. En el menú ⚙ de la lista, elegir **Importar registros** y subir el archivo.
4. Hacer clic en **Probar**. Si no hay errores, en **Importar**.

Cada concesionario importado queda con su equipo de ventas, igual que al crearlo a mano. Los líderes se eligen
después, equipo por equipo.

### Un vendedor en dos concesionarios

1. Entrar a **CRM ‣ Configuración ‣ Ajustes** y activar **Varios equipos**.
2. Abrir el equipo de ventas del segundo concesionario y agregar al vendedor entre los miembros.

Sin ese ajuste, un usuario es miembro de un solo equipo.

Los equipos con el mismo supervisor forman su zona. La lista de equipos se puede agrupar por
**Supervisor de Zona**.

Para cargar muchos usuarios de una vez, ver [Dar de alta muchos usuarios](alta-masiva.md).

## Asignar el nivel de un usuario

1. Entrar a **Ajustes ‣ Usuarios** y abrir el usuario.
2. En la sección de Ventas, completar el permiso de Ventas y **Nivel Comercial (Cotizador)** según la tabla.

| Nivel | Permiso de Ventas | Nivel Comercial (Cotizador) |
|---|---|---|
| Vendedor | Solo sus documentos. | Sin elegir: **Vendedor (solo lo suyo)**. |
| Líder de concesionario | Solo sus documentos. | **Líder de Concesionario**. |
| Supervisor de zona | Solo sus documentos. | **Supervisor de Zona**. |
| Gerencia | Todos los documentos, o administrador. | Sin elegir. |

Un líder ve lo de todos los equipos que lidera, y un supervisor, lo de todos los que supervisa: no hace falta un
usuario por zona.

## Usuarios externos

Al crear un usuario interno con un correo que no es de Crucianelli, queda marcado solo como
**Usuario externo (concesionario)**, en **Origen del Usuario (Cotizador)**. Un usuario externo:

- ve solo los clientes de su concesionario: los que cargan él o sus compañeros, y los de las cotizaciones de su
  concesionario;
- no ve ninguna cuenta bancaria;
- no ve lo que no tiene vendedor y no es de su concesionario, por ejemplo las solicitudes de la tienda web;
- al cargar un cliente, completa solo razón social, CUIT, correo, teléfono, localidad y provincia, y no puede
  repetir un CUIT de su concesionario.

## Pantalla de inicio

Al entrar, desde la PC o la app del celular, los usuarios internos (personal y concesionarios) ven el menú de
apps y eligen a dónde ir; sin esto, Odoo abría Conversaciones. Se activa solo al crear el usuario.

- Para que un usuario entre directo a otra pantalla, completar **Acción inicial** en su usuario.
- Para que entre como antes, desmarcar **Redirect to Home** en la pestaña **Preferencias** de su usuario.

Las apps que ve son las de sus permisos, que se le dan al crear el usuario.

:::{note}
Si un empleado de Crucianelli quedó marcado como externo, quitarle **Usuario externo (concesionario)** en su
usuario. Los dominios de correo del personal se definen en un parámetro del sistema: ver
[Operación técnica](../operacion.md#parámetros-del-sistema).
:::

## Compartir un cliente con un concesionario

Sirve para que un concesionario vea un cliente de la base de Crucianelli.

1. Abrir el cliente.
2. En la pestaña de ventas y compras, agregar el concesionario en **Concesionarios**.

También se comparte solo al crear una cotización con ese cliente y ese concesionario.

:::{tip}
Si el mismo cliente trabaja con dos concesionarios, cada uno tiene su ficha. Para verlo unificado, agrupar el
análisis de ventas por **CUIT**.
:::

## Al actualizar desde una versión anterior a la 19.0.2.6.0

Hasta esa versión el concesionario era solo un equipo de ventas. La actualización enlaza cada equipo con la
empresa del contacto de su líder y la marca como concesionario, con el supervisor que tenía el equipo.

1. Actualizar el módulo `concesionarios` y después `cotizador`.
2. Entrar a **Ventas ‣ Configuración ‣ Configurador Sembradoras ‣ Concesionarios** y comprobar que estén todos.
3. Si falta alguno, su equipo quedó como equipo interno porque el contacto del líder no depende de una empresa.
   Abrir el equipo de ventas y elegir la empresa en **Concesionario**.

:::{seealso}
[Seguridad](../seguridad.md#usuarios-externos-concesionarios): cómo se controla lo que ve un usuario externo.
:::

## Lo que no se ve

Odoo trae campos, botones y menús que por ahora no se usan. Quedan solo para los administradores (*Administrador
del Configurador* o administrador de Odoo); nada se borra.

| Pantalla | Qué no ve quien no es administrador |
|---|---|
| Cotización | **Crear factura**, el contador **Facturas**, los botones de cobro, **Dirección de factura**, **Dirección de entrega**, **Términos de pago**, **Términos y condiciones** y la pestaña **Creador de cotizaciones**. |
| Oportunidad | **Enriquecer**, **Reunión**, **Visitas a página**, **Leads similares**, la **Probabilidad** y la pestaña **Información adicional**. |
| Contacto | **Reuniones**, **Puesto de trabajo**, **Sitio web**, **Idioma**, **Propiedades**, **ID de la empresa**, **Referencia**, **Industria**, **GLN** y **Método de entrega**. |
| Menú de Ventas | **Por facturar** y **Productos**. |
| Menú del CRM | **Mis actividades**, **Mis cotizaciones**, **Equipos**, **Clientes** y los reportes **Pronóstico**, **Leads** y **Actividades**. |
| Otras aplicaciones | **Calendario**, **Tableros**, **Sitio web**, **Aplicaciones**, y los **Canales** y la **Configuración** de Conversaciones. |

En el equipo de ventas, que cargan solo administradores, no se muestran para nadie el alias de correo, el
objetivo de facturación, la asignación automática de leads ni las casillas **Flujo** y **Leads**.

Para volver a mostrar algo hay que pedirlo: se saca de una lista en el código
([Seguridad](../seguridad.md#pantallas-sin-lo-que-no-se-usa)).


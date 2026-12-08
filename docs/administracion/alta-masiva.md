# Dar de alta muchos usuarios

Crea de una vez los usuarios de los concesionarios desde un Excel, los suma al equipo de ventas de su
concesionario y les manda la invitación para elegir su contraseña. Lo hace un administrador de Odoo.

Usa el módulo **Alta masiva de usuarios** (`usuarios_masivos`), que es independiente del cotizador.

## Antes de empezar

- El módulo **Alta masiva de usuarios** instalado.
- Los concesionarios ya creados, a mano o [desde un Excel](usuarios.md#cargar-muchos-concesionarios-desde-un-excel).
  El equipo de ventas de cada uno se llama igual que el concesionario.
- Un servidor de correo saliente: sin él, las invitaciones no salen.

## Preparar el Excel

1. Entrar a **Ajustes ‣ Usuarios y compañías ‣ Alta masiva de usuarios** y crear un lote.
2. En **Tipo de usuario**, elegir **Usuarios internos**.
3. En **Grupos de la plantilla**, elegir los grupos que van a hacer falta: el permiso de Ventas de solo sus
   documentos y, si en el lote hay líderes, **Líder de Concesionario**.
4. Hacer clic en **Descargar plantilla**.
5. Completar una fila por usuario:

   | Columna | Qué va |
   |---|---|
   | `Nombre` | Nombre y apellido. |
   | `Correo` | Su correo. Es también el usuario con el que entra. |
   | `Equipo de ventas` | El nombre exacto del concesionario. |
   | Una columna por grupo | Una `x` en los grupos que le tocan. |

## Cargar el lote

1. Subir el archivo en **Excel** y hacer clic en **Analizar archivo**. Muestra, fila por fila, qué se haría. No
   crea nada.
2. Corregir en el Excel las filas con error y volver a analizar.
3. Hacer clic en **Crear usuarios**. Crea los de las filas válidas.
4. Las invitaciones salen solas, de a 30. El lote muestra cuántas están pendientes, enviadas y fallidas.

## Después de cargar

1. Abrir el equipo de ventas de cada concesionario y elegir a su líder. La carga suma a todos como miembros.
2. Comprobar un usuario: tiene que estar marcado como **Usuario externo (concesionario)**. Se marca solo cuando
   el correo no es del dominio de Crucianelli.

## Qué hace con cada fila

- Un correo que ya es de un usuario, activo o archivado, se saltea: no se modifica ni se le escribe.
- Un correo inválido o repetido en el archivo, una fila sin nombre o un equipo de ventas que no existe quedan
  como error en su fila. Las demás se cargan igual.
- Si ya hay un único contacto con ese correo y sin usuario, el usuario nuevo se enlaza a ese contacto.
- Un lote admite hasta 2000 filas.

## Si algo sale mal

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| El análisis se frena por una columna. | El encabezado no es un grupo conocido. | Usar los encabezados tal cual vienen en la plantilla. |
| «No existe un equipo de ventas con ese nombre.» | El nombre no coincide con el del concesionario. | Copiarlo de la lista de concesionarios. |
| Alguien no recibió la invitación. | Quedó pendiente o falló. | En la lista de usuarios, elegirlo y usar **Acción ‣ Enviar invitación (en tandas)**. |
| Un vendedor tiene que estar en dos concesionarios. | La plantilla admite un solo equipo. | Agregarlo a mano al segundo, como indica [Configurar concesionarios y niveles](usuarios.md#un-vendedor-en-dos-concesionarios). |

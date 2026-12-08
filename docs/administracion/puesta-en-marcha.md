# Poner en marcha el cotizador

Pasos para dejar el cotizador listo para cotizar después de instalarlo. Los hace el Administrador del
Configurador, con permisos de administración de Odoo para las monedas y los usuarios.

## Antes de empezar

- El módulo instalado. Ver [Despliegue](../despliegue.md).
- La planilla de configuraciones de las máquinas.

## Preparar monedas y precios

1. En la configuración de Contabilidad, activar las monedas de la matriz, por ejemplo USD, y cargar sus tasas,
   aunque la compañía trabaje en otra moneda.
2. Crear una lista de precios en la moneda en que se cotiza.
3. En los [ajustes](ajustes.md), elegir esa lista en **Lista de Precios de Cotizaciones**.

## Dar permisos

1. Entrar a **Ajustes ‣ Usuarios** y abrir el usuario que mantiene la matriz.
2. En **Configurador de Sembradoras**, elegir **Administrador del Configurador**.
3. [Configurar los concesionarios y los niveles](usuarios.md) del resto de los usuarios.

Al instalar el módulo, el administrador de Odoo ya tiene ese permiso.

## Cargar los datos

1. [Importar la matriz](matriz-importar.md).
2. [Cargar los planes de pago](planes-pago.md).
3. Si se usa la Nota de Venta, [cargar las bonificaciones y los anexos técnicos](nota-venta.md).

## Abrir la tienda

1. Publicar las máquinas en el sitio web.
2. [Configurar la tienda](tienda.md): el modo, el captcha y los límites del formulario.

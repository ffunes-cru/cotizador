# Corregir la matriz a mano

Una corrección puntual se puede hacer directamente en Odoo, sin importar. Lo hace el Administrador del
Configurador desde **Ventas ‣ Configuración ‣ Configurador Sembradoras**.

:::{important}
La próxima importación de esa máquina pisa lo que se cambió a mano. El cambio tiene que estar también en la
planilla.
:::

## Qué se corrige en cada menú

| Menú | Para qué |
|---|---|
| **Matriz Base (Datos Raw)** | Las configuraciones de cada máquina, con su precio y su descripción. |
| **Accesorios por Configuración** | El precio de un accesorio en cada configuración, si es estándar y su cantidad fija. |
| **Reglas de Accesorios** | Grupos de excluyentes, de "requiere otro" y de opción única. |

Al guardar, Odoo valida que el equipamiento estándar siga siendo una elección posible. Por ejemplo, que un grupo
de opción única tenga exactamente un estándar.

Las reglas creadas a mano no las borra el importador.

## Agregar un accesorio a mano

1. Crear el producto en la categoría de accesorios, o en una subcategoría de cantidad.
2. Completar **Modelo de Máquina** y **Moneda del Cotizador**.
3. En **Matriz Base (Datos Raw)**, abrir cada configuración donde va y agregar la línea con su precio, sus reglas
   y la marca **Estándar** si corresponde.

:::{note}
El importador reconoce solo lo que creó él. Si después se importa una planilla con un accesorio del mismo nombre
para esa máquina, crea otro producto. Conviene cargarlo por planilla desde el principio.
:::

## Cargar descripciones técnicas

Los textos técnicos de una máquina pueden depender de la configuración.

1. Abrir la ficha de la máquina y la pestaña **Descripción Paramétrica**.
2. Agregar una regla con sus **Atributos Requeridos**, que son los valores para los que vale, y su texto.
3. Completar **Descripción General de Respaldo (Fallback)**, que se usa si ninguna regla aplica.

Si varias reglas aplican a una configuración, gana la más específica.

## Cambiar datos de un producto

| Dato | Dónde | Qué controla |
|---|---|---|
| **Moneda del Cotizador** | Ficha de máquinas y accesorios. | Moneda de sus precios de matriz. La fija el importador. Al cambiarla, revisar los precios. |
| **Modelo de Máquina** | Ficha de accesorios. | Máquina a la que pertenece el accesorio. |
| **Atributo de Cantidad (Cotizador)** | Categoría de producto. | Los accesorios de la categoría van por cantidad, según ese atributo. |
| **Cantidad (Cotizador)** | Valor de atributo. | El número de ese valor: `16 Líneas` es 16. |
| **Mostrar en Descripción** | Atributo. | Si el atributo aparece en la descripción de la línea de la cotización. |

# Cargar códigos de ingeniería

Cada configuración de una máquina tiene su código de Teamcenter, que queda como referencia interna del producto.
Los carga el Administrador del Configurador con un archivo que completa Ingeniería.

## Generar la plantilla

1. Abrir la ficha de la máquina.
2. Hacer clic en **Códigos Teamcenter**.
3. Hacer clic en **Generar Plantilla Espejo**. Se descarga un archivo con una fila por configuración.
4. Enviar el archivo a Ingeniería para que complete la columna `CODIGO_INGENIERIA_TEAMCENTER`.

## Cargar los códigos

1. Abrir de nuevo **Códigos Teamcenter** en la ficha de la máquina.
2. Subir el archivo completado, en Excel o CSV.
3. Hacer clic en **Analizar y Simular Coincidencias**. Muestra qué código va a cada configuración, sin cambiar
   nada.
4. Si algo no coincide, corregir el archivo y hacer clic en **Subir otro archivo**.
5. Hacer clic en **Aplicar Códigos en Firme**.

:::{note}
Si el servidor no tiene lo necesario para generar Excel, la plantilla se descarga en CSV.
:::

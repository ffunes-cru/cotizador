# Importar la matriz

La matriz se mantiene en la planilla de configuraciones (Excel, Google Sheets o una planilla de Odoo) y se carga
con el importador. Lo hace el Administrador del Configurador.

:::{important}
Cada máquina importada queda igual a su hoja. Las configuraciones que no están en la hoja se borran y los
accesorios que no están se archivan, porque pueden estar en cotizaciones viejas. Las máquinas de las hojas no
marcadas no se tocan.
:::

## Antes de empezar

- La planilla con el formato de [Formato de la planilla](../importador.md).
- La moneda de la planilla activa en Odoo.
- Para importar una planilla de Odoo, el módulo de planillas del cotizador instalado.

## Analizar la planilla

1. Entrar a **Ventas ‣ Configuración ‣ Configurador Sembradoras ‣ Importar Configuraciones**.
2. En **Archivos CSV o Excel**, subir el archivo. Con el módulo de planillas, elegir antes en **Origen** entre
   **Archivos CSV o Excel** y **Planilla de Odoo**.
3. En **Moneda de los Precios**, elegir la moneda de la planilla.
4. En **Hojas a importar**, marcar las hojas de las máquinas que se quieren cargar.
5. Hacer clic en **📊 Analizar**.

El análisis no cambia nada. Muestra:

- los errores, con hoja, fila y columna;
- lo que va a cambiar en cada máquina: configuraciones nuevas, modificadas y que se borran, y accesorios nuevos
  y archivados. Lo que se borra aparece en rojo;
- las filas de datos ocultas que no se leyeron;
- **Matriz leída (CSV)**, para descargar y revisar lo que se leyó.

## Corregir errores

Con errores, el botón de importar no aparece.

1. Corregir la planilla.
2. Hacer clic en **Cargar otros archivos**.
3. Volver a analizar.

Los mensajes están explicados en [Formato de la planilla](../importador.md#10-errores-frecuentes).

## Importar

1. Revisar lo que va a cambiar. Si una máquina que no cambió muestra configuraciones que se borran, algo de la
   planilla no coincide con lo cargado: no importar hasta entender por qué.
2. Hacer clic en **📥 Importar**.

Se escribe todo junto: si algo falla, no queda nada a medias. El detalle de los cambios queda en el historial de
cada máquina. Para dar de baja una máquina entera, archivarla.

## Cuidados con la planilla

- Lo oculto no se lee. Las filas y columnas ocultas son para cálculos auxiliares. Una fila de datos oculta por
  error borra esa configuración: el análisis la lista.
- Una máquina va en una sola hoja marcada. Si hay una copia de la hoja, no marcarla junto con la original.
- Códigos con ceros a la izquierda (`001`): dar a la columna formato de texto, o se leen como `1`.
- Archivos generados por programas: abrirlos y guardarlos en Excel, LibreOffice o Google Sheets antes de
  importar. Si no, las fórmulas no tienen valor y el análisis lo avisa.
- Desde Google Sheets, descargar la planilla como Microsoft Excel (.xlsx).
- En una planilla de Odoo, las fórmulas se calculan al analizar e incluyen los cambios que alguien esté
  haciendo en ese momento. Una hoja nueva o renombrada aparece en la lista después de cerrar la planilla.

:::{tip}
En un entorno con datos, analizar primero una máquina que no cambió: tiene que dar 0 configuraciones nuevas y
0 borradas.
:::

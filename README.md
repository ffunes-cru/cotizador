# Cotizador de Sembradoras (Odoo 19)

Módulo de Odoo 19 para cotizar maquinaria agrícola configurable de Crucianelli:

- **Matriz de ingeniería**: configuraciones válidas de cada máquina con su precio, accesorios compatibles,
  reglas entre accesorios y equipamiento estándar. Se carga y se actualiza por CSV, Excel o planillas de Odoo
  (módulo `cotizador_spreadsheet`), también con la planilla de configuraciones tal como se trabaja.
- **Configurador del vendedor** en la cotización y **configurador paso a paso en la tienda**, con
  solicitud de cotización al CRM.
- **Cotización** con secciones, cascada de totales (descuentos, toma de usados), planes de pago, modos de
  aceptación en el portal, reporte PDF y consulta crediticia al BCRA.
- Precios en la **moneda de cada producto**, pasados por las listas de precios de Odoo.

**Autor:** Franco Funes · **Licencia:** AGPL-3 ·
**Depende de:** `sale`, `sale_crm`, `crm`, `portal`, `website_sale`, `base_import_module`.

## Documentación

**Sitio con buscador**: <https://ffunes-cru.github.io/cotizador/>. Se publica solo con cada push a `main`
(`.github/workflows/docs.yml`).

Está separada según quién la lee. Las guías de uso y de administración son tutoriales paso a paso, sin código; la
parte de desarrollo explica el diseño y se apoya en el código.

| Para quién | Qué hay |
|---|---|
| Todos | [Introducción](docs/uso/index.md): qué hace el cotizador y quién hace qué. [Conceptos](docs/conceptos.md): el glosario completo y un ejemplo de punta a punta. |
| Vendedor | Tutoriales: [crear una cotización](docs/uso/cotizacion-crear.md), [configurar una máquina](docs/uso/configurar.md), [descuentos, recargos y usados](docs/uso/descuentos.md), [plan de pago](docs/uso/planes-pago.md), [BCRA](docs/uso/bcra.md), [imprimir y enviar](docs/uso/imprimir.md), [firma del cliente](docs/uso/firma.md), [Nota de Venta](docs/uso/nota-venta.md), [solicitudes de la tienda](docs/uso/tienda.md), [niveles de usuario](docs/uso/niveles.md) y [problemas frecuentes](docs/uso/problemas.md). |
| Administrador | [Administración](docs/administracion/index.md): puesta en marcha, concesionarios y niveles, importación de la matriz, [formato de la planilla](docs/importador.md), correcciones a mano, Teamcenter, planes de pago, Nota de Venta, tienda, ajustes y problemas comunes. |
| Quien lo mantiene | [Conceptos de Odoo](docs/odoo.md), [Arquitectura](docs/arquitectura.md), [Flujos](docs/flujos.md), [Seguridad](docs/seguridad.md), [Recetas](docs/recetas.md), [Despliegue](docs/despliegue.md), [Operación técnica](docs/operacion.md), [Herramientas](docs/herramientas.md), [Pendientes](docs/pendientes.md), [Mantenibilidad](docs/mantenibilidad.md) y [Referencia](docs/referencia.md) (generada desde Odoo). |

El sitio agrega la referencia del código: una página por archivo Python, con el docstring, el código y un grafo
de llamadas de cada función. Se genera con Sphinx: ver
[Herramientas](docs/herramientas.md#sitio-de-documentación-sphinx). Los diagramas son
[Mermaid](https://mermaid.js.org/): GitHub y el sitio los dibujan solos.

## Ramas y despliegue

| Rama | Contenido |
|---|---|
| `main` | Principal. Cada push corre los tests y se despliega en **staging**. |
| `poc/studio-precios` | Pruebas de concepto archivadas: *Configurador Studio* (editor visual de la matriz) y *Asistente de Precios* (ajustes de precio en bloque). No se mantienen; la matriz se edita con el importador. |

**Producción** se despliega con un tag de la versión del manifiesto sobre un commit de `main`
(`git tag v2.1.0 && git push origin v2.1.0`, o con la serie: `v19.0.2.1.0`). Ver [Despliegue](docs/despliegue.md).

## Inicio rápido

```bash
# Instalar o actualizar (y reiniciar el servidor)
.venv/bin/python odoo-bin -d <base> -u cotizador --stop-after-init

# Tests del módulo, en una base de prueba
.venv/bin/python odoo-bin -d <base_de_prueba> -i cotizador --test-tags /cotizador --stop-after-init --http-port 8299

# Generar el sitio de documentación (abrir docs/_build/html/index.html)
uv run --no-project --with-requirements docs/requirements.txt sphinx-build -W --keep-going docs docs/_build/html
```

Después de instalar: activar la moneda de la matriz, elegir la *Lista de Precios de Cotizaciones* e
importar la matriz (ver [Poner en marcha el cotizador](docs/administracion/puesta-en-marcha.md)).

Opcional: `openpyxl` (plantilla Excel de Teamcenter, sin él se usa CSV; e importar .xlsx), Chrome y `websocket-client` para
los tours de navegador. Para generar el sitio de documentación, Graphviz y los paquetes de `docs/requirements.txt`.

## Licencia

AGPL-3.0 o posterior: software libre. Ver [`LICENSE`](https://github.com/ffunes-cru/cotizador/blob/main/LICENSE).

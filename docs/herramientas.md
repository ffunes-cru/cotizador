# Herramientas de desarrollo

Comandos para trabajar en el módulo y cómo se genera este sitio.

## Comandos frecuentes

Desde la carpeta de Odoo, con el entorno virtual. Las opciones están explicadas en
[Conceptos de Odoo](odoo.md#tests).

```bash
# Actualizar el módulo después de cambiar código (y reiniciar el servidor)
.venv/bin/python odoo-bin -d <base> -u cotizador --stop-after-init

# Tests del módulo, en una base de prueba (nunca la de producción)
.venv/bin/python odoo-bin -d <base_de_prueba> -i cotizador --test-tags /cotizador --stop-after-init --http-port 8299

# Un solo test
.venv/bin/python odoo-bin -d <base_de_prueba> --test-tags /cotizador:TestConfigurator.test_confirm_sections_and_choice_rules --stop-after-init --http-port 8299

# Regenerar docs/referencia.md (el test test_documentacion falla si quedó desactualizado)
.venv/bin/python odoo-bin shell -d <base_de_prueba> --no-http <<< "from odoo.addons.cotizador.tools.documentacion import escribir; escribir(env)"

# Complejidad ciclomática (regenera docs/mantenibilidad.md), desde la carpeta del módulo; no necesita Odoo
uv run --no-project --with lizard==1.25.0 python tools/complejidad.py
```

- Los tours de navegador necesitan Chrome y el paquete `websocket-client` en el entorno virtual
  (`uv pip install --python .venv/bin/python websocket-client`); si faltan, Odoo los omite sin fallar.
- `-i` sobre un módulo ya instalado **no** lo actualiza: para código nuevo usar `-u`.

## Pruebas basadas en propiedades

Los `tests/test_prop_*.py` usan [Hypothesis](https://hypothesis.readthedocs.io/). No prueban un caso pensado por
alguien: arman cientos de datos o secuencias de operaciones al azar y, después de cada paso, verifican los
invariantes del módulo (issue #53). Si alguno se rompe, Hypothesis achica el caso hasta la secuencia mínima que lo
rompe y la muestra en el log.

| Archivo | Qué arma al azar | Qué verifica |
|---|---|---|
| `test_prop_configurador.py` | Matrices con reglas de opción única, exclusión e inclusión, y selecciones de accesorios. | Que el importador y el servidor acepten exactamente lo que dicen las reglas de [importador.md](importador.md), y que la cotización quede con lo elegido. |
| `test_prop_nota_venta.py` | Bonificación, ajustes, plan, monto a facturar, porcentajes de bonificación y reconfirmaciones, por el personal y el concesionario. | Los importes contra un cálculo de referencia, la comisión nunca negativa y que el concesionario no vea el desglose. |
| `test_prop_cotizacion.py` | Máquinas, productos de tres alícuotas, cambios de líneas, descuentos y recargos, plan, usado, confirmar. | La cascada por alícuota contra un cálculo de referencia, una línea por alícuota, montos fijos quietos, un solo plan y la oportunidad al día. |
| `test_prop_visibilidad.py` | Operaciones de dos concesionarios, un supervisor y el personal sobre contactos, cotizaciones y oportunidades de cualquiera. | Que cada uno vea exactamente lo suyo y que nada de lo que hace un concesionario le muestre algo al otro. |

Hypothesis no es dependencia del módulo: sin él estas pruebas se saltean. El CI lo instala y las exige.

```bash
# Una vez: Hypothesis en el entorno virtual de Odoo
uv pip install --python .venv/bin/python hypothesis

# Solo las pruebas de propiedades
.venv/bin/python odoo-bin -d <base_de_prueba> --test-tags '/cotizador:TestPropiedadesCotizacion' --stop-after-init --http-port 8299
```

| Variable de entorno | Para qué |
|---|---|
| `COTIZADOR_HYPOTHESIS_EJEMPLOS` | Cantidad de ejemplos o secuencias de cada prueba (menos, para probar rápido; más, para buscar a fondo). |
| `COTIZADOR_HYPOTHESIS_AL_AZAR=1` | Casos distintos en cada corrida. Por defecto son siempre los mismos, para que el CI no falle un día sí y otro no. |
| `COTIZADOR_HYPOTHESIS_MOTIVOS=1` | En el log, además, el motivo de cada operación rechazada. |
| `COTIZADOR_EXIGIR_HYPOTHESIS=1` | Que falte Hypothesis sea un error (lo usa el CI). |

## Sitio de documentación (Sphinx)

[Sphinx](https://www.sphinx-doc.org/) es la herramienta con la que Odoo arma su propia documentación. Acá genera
un sitio web navegable, con buscador, que junta en un solo lugar:

- estos documentos, con sus diagramas;
- la **referencia del código**: una página por archivo Python de `models/`, `controllers/`, `tools/` y
  `migrations/`. De cada función muestra la firma, el docstring, el código y un **grafo de llamadas**.

El sitio no se guarda en git: se genera cuando se lo quiere ver. No necesita Odoo instalado, porque lee el código
sin importarlo.

```bash
# Una vez: instalar Graphviz, que dibuja los grafos (Arch: pacman -S graphviz; Debian/Ubuntu: apt install graphviz)
# Desde la carpeta del módulo:
uv run --no-project --with-requirements docs/requirements.txt sphinx-build -W --keep-going docs docs/_build/html
# Abrir docs/_build/html/index.html en el navegador
```

Sin `uv`: `pip install -r docs/requirements.txt` en un entorno virtual aparte y después el mismo `sphinx-build`.

| Archivo | Qué hace |
|---|---|
| `docs/conf.py` | Configuración del sitio. |
| `docs/index.md` | Portada (el `README.md`) y menú. Un documento nuevo de `docs/` se agrega a mano en el `toctree` que corresponda. |
| `docs/_ext/odoo_codigo.py` | Extensión propia: arma las páginas de código y los grafos. Un archivo Python nuevo aparece solo. |
| `docs/requirements.txt` | Paquetes que hacen falta para generarlo. |

La opción `-W` hace fallar la generación ante cualquier advertencia, por ejemplo un enlace roto entre documentos.

El sitio se publica en <https://ffunes-cru.github.io/cotizador/> con cada push a `main`
(`.github/workflows/docs.yml`), con el mismo comando: una advertencia corta la publicación. Conviene generarlo en
local antes de mergear un cambio de documentación.

### Enlaces al código

En los documentos, un archivo del módulo se enlaza con su ruta relativa, por ejemplo
`[models/plan_pago.py](../models/plan_pago.py)`. En GitHub el enlace abre el archivo. En el sitio lleva a la
página de código de ese archivo; si el archivo no tiene página (JS, XML), abre GitHub.

### Grafos de llamadas

El grafo de una función muestra a la izquierda quién la llama y a la derecha a quién llama, hasta dos niveles.
Cada caja lleva a esa función.

| En el grafo | Qué es |
|---|---|
| Caja violeta | La función que se está viendo. |
| Caja gris | Otra función del módulo. |
| Nota amarilla | Algo de Odoo que la llama sin que figure en el código Python: un botón de una vista, un cron, una acción de servidor, una ruta HTTP, un campo calculado, un decorador del ORM (`depends`, `constrains`, `onchange`) o un `orm.call` del JS. |
| Línea punteada | Llamada supuesta por el nombre del método. |

Los grafos salen de leer el código, las vistas y el JS, sin ejecutarlos. La extensión sabe de qué modelo es
`self`, un bucle sobre `self`, `self.env['modelo']` y un campo relacional (`self.modelo_id.metodo()`). Cuando no
lo sabe (un parámetro, por ejemplo), enlaza la llamada solo si en todo el módulo hay un único método con ese
nombre, y la dibuja punteada. Si hay más de uno, no dibuja nada.

**Qué no muestran:**

- las llamadas al propio Odoo (`write`, `search`…) y a `super()`;
- las que se arman en tiempo de ejecución (`getattr(self, nombre)`);
- el código JS, que no tiene páginas propias: solo aparece como origen de un `orm.call`.

La lista completa de botones y llamadas del JS, leída del Odoo instalado y no del código, está en la
[referencia generada](referencia.md).

## Ver también

- [Operación técnica](operacion.md): parámetros del sistema y problemas del servidor.
- [Recetas](recetas.md#documentar-código): cómo se documenta el código.
- [Sphinx](https://www.sphinx-doc.org/es/master/) · [MyST, Markdown para Sphinx](https://myst-parser.readthedocs.io/) · [Graphviz](https://graphviz.org/)

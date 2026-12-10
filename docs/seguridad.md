# Seguridad

## Quién puede qué

| Acción | Visitante | Cliente portal | Vendedor (usuario interno) | Administrador del Configurador |
|---|---|---|---|---|
| Ver la matriz en la tienda (combinaciones y precios de su lista) | ✔ | ✔ | ✔ | ✔ |
| Pedir cotización desde la tienda | ✔ (solo lead, con límites) | ✔ (oportunidad + cotización) | ✔ | ✔ |
| Leer configuraciones, accesorios, reglas, planes | — | — | ✔ | ✔ |
| Cotizar con el configurador, descuentos, usados, plan de pago, BCRA | — | — | ✔ (en las cotizaciones que puede editar según su [nivel](#niveles-comerciales-concesionario-zona-gerencia)) | ✔ |
| Modificar la matriz, reglas, descripciones y planes de pago | — | — | — | ✔ |
| Importador, Teamcenter | — | — | — | ✔ |

El grupo *Administrador del Configurador* (`cotizador.group_cotizador_manager`) incluye a *Ventas / Usuario:
solo sus documentos*. Al instalar lo reciben `admin` y el superusuario; los demás se asignan en *Ajustes ›
Usuarios › Configurador de Sembradoras*. La matriz de permisos completa está en la
[referencia](referencia.md#permisos-por-modelo).

## Niveles comerciales (concesionario, zona, gerencia)

Pedido en el issue #1. Se apoya en el estándar de Ventas y agrega solo lo que falta:

- **El concesionario es la empresa** (`res.partner` con `es_concesionario`, módulo `concesionarios`), con su
  **equipo de ventas** (`crm.team`). Las reglas del cotizador miran el equipo: el líder estándar (`user_id`) es
  el usuario administrador del concesionario y los miembros, sus vendedores. `cotizador_supervisor_id`
  (*Supervisor de Zona*, [`models/crm_team.py`](../models/crm_team.py)) se lee de la empresa en los equipos de
  concesionarios y es propio en los equipos internos: la zona son los equipos con el mismo supervisor.
- **Grupos**: los estándar de Ventas (*solo sus documentos*, *todos los documentos*, *administrador*) más el
  privilegio *Nivel Comercial (Cotizador)* con dos grupos, que implican *solo sus documentos*:
  `cotizador.group_lider_concesionario` y `cotizador.group_supervisor_zona`.
- **Reglas** ([`security/cotizador_security.xml`](../security/cotizador_security.xml)): Odoo combina con OR las reglas de los grupos del usuario, así
  que las nuevas **amplían** la regla estándar "solo sus documentos" (`user_id` = el usuario, o vacío).

| Grupo | Modelos | Dominio | Permisos |
|---|---|---|---|
| Líder de Concesionario | `sale.order`, `sale.report`, `crm.lead`, `crm.activity.report` | `team_id.user_id = usuario` | Todos |
| | `sale.order.line` | `order_id.team_id.user_id = usuario` | Todos |
| Supervisor de Zona | `sale.order`, `sale.report`, `crm.lead`, `crm.activity.report` | `team_id.cotizador_supervisor_id = usuario` | Solo lectura |
| | `sale.order.line` | `order_id.team_id.cotizador_supervisor_id = usuario` | Solo lectura |

En la cotización y en la oportunidad, *Concesionario* (`concesionario_id`) es la empresa del equipo del vendedor,
relacionado y guardado (`team_id.concesionario_id`) para filtrar y agrupar; el equipo lo calcula Odoo a partir del
vendedor. Un equipo interno no tiene concesionario. El supervisor
escribe solo lo suyo por la regla estándar. Al asignar una cotización (cambiar *Vendedor*), Odoo
controla el permiso **antes** de escribir, cuando todavía es suya; desde ahí queda en solo lectura. La
oportunidad la actualiza `sale.order._sync_with_crm()` con `sudo()`, porque en ese momento deja de ser del
supervisor. Los contactos y las facturas los restringe la sección siguiente, solo para usuarios externos.
Tests: [`tests/test_niveles_usuario.py`](../tests/test_niveles_usuario.py).

## Usuarios externos (concesionarios)

Auditoría de seguridad de 11/2026. Los concesionarios y sus vendedores son usuarios **internos** que no son de
Crucianelli: sin esto veían todos los contactos (la base copiada de SAP y los clientes de otros concesionarios),
sus cuentas bancarias y las cotizaciones sin vendedor, como las de la tienda web.

- **Quién es externo:** el grupo *Usuario externo (concesionario)* (`cotizador.group_usuario_externo`, privilegio
  *Origen del Usuario (Cotizador)*). Se asigna solo al crear un usuario interno, al cambiarle el correo o al pasarlo
  de portal a interno, si su correo (el login, o el email si el login no es un correo) no es de un dominio de
  `cotizador.dominios_internos` (por defecto `crucianelli.com`). Nunca a un administrador (Ajustes) ni al
  superusuario. Se puede quitar a mano y se respeta; nunca se quita solo ([`models/res_users.py`](../models/res_users.py)).
- **De quién es cada cliente:** `res.partner.cotizador_concesionario_ids` (*Concesionarios*, pestaña *Ventas y
  compras*, solo visible para el personal). Va en el contacto comercial; sus contactos hijos lo heredan. Se completa
  solo: con los concesionarios de un externo que crea el cliente, y con el equipo de cada cotización u oportunidad
  en la que aparece ([`models/res_partner.py`](../models/res_partner.py)). Un externo no lo puede cambiar, y solo comparte clientes que ya ve:
  Odoo no verifica la lectura al escribir un many2one (por ejemplo, el cliente de una cotización por RPC).
  Por eso la cotización controla, **antes de escribir**, que el usuario pueda leer el cliente y la
  oportunidad que le pone (`sale.order._cotizador_check_enlaces()`): la sincronización con el CRM corre con
  sudo y, sin el control previo, compartiría el cliente o tomaría una oportunidad ajena.
- **Alta de clientes:** el formulario de contacto le muestra a un externo solo razón social, CUIT, correo, teléfono,
  localidad y provincia (`view_partner_form_cotizador_externo`; minimización de datos). Es solo la vista: el servidor
  no rechaza otros campos, porque flujos estándar como convertir una oportunidad copian la dirección al cliente.
- **CUIT repetido:** un externo no puede cargar (ni cambiar a) un CUIT que ya tiene un cliente de sus concesionarios;
  el error dice cuál es (`_cotizador_check_cuit_repetido()`). Si el CUIT es de otro concesionario o de la base de
  Crucianelli, **no se le avisa**, porque sería revelar que ese cliente existe: carga su propia ficha. Por eso un
  cliente puede tener varias fichas; el *Análisis de ventas* agrupa por **CUIT** (`sale.report.cotizador_cuit`, sin
  guiones) para verlo unificado ([`models/sale_report.py`](../models/sale_report.py)).
- **Reglas** (`rule_externo_*`): son **globales**, porque las de grupo se suman con OR a las estándar y no podrían
  restringir. Su dominio es `[(1, '=', 1)]` para quien no es externo.

| Modelo | Un externo ve |
|---|---|
| `res.partner` | Los clientes de sus concesionarios (como líder o miembro del equipo) y sus contactos; los que creó; los usuarios internos (aparecen como vendedor o seguidor), la empresa y su propia empresa. **No** ve la base de Crucianelli ni los clientes de otros concesionarios. |
| `res.partner.bank` | Ninguna cuenta bancaria. |
| `sale.order`, `sale.order.line`, `sale.report`, `crm.lead` | Lo que ya le permiten sus grupos, salvo lo que **no tiene vendedor** y no es de sus concesionarios. |
| `account.move`, `account.move.line` | Lo que ya le permiten sus grupos, salvo las facturas sin vendedor. |
| `discuss.channel` | Solo los canales y chats de los que es miembro: puede chatear con el personal, pero no lee los canales públicos (issue #23). |
| `calendar.event` | Solo las reuniones que organiza o a las que lo invitan. |
| Ausencias (`hr.leave`, `hr.leave.allocation`, `hr.leave.report`, `hr.leave.report.calendar`) | Nada. Ausencias no es dependencia del cotizador: el bloqueo se aplica por nombre de modelo en [`models/ir_rule.py`](../models/ir_rule.py) y tiene efecto solo si está instalada. |

### Pantallas sin lo que no se usa

Lo que Odoo trae y por ahora no se usa queda solo para el *Administrador de Concesionarios* (lo es el
*Administrador del Configurador*). El mecanismo es del módulo `concesionarios`: cada modelo lista en
`_concesionarios_solo_admin()` las expresiones XPath de lo que reserva, y `ir.ui.menu._concesionarios_menus_solo_admin()`
los menús; lo que no existe se ignora. Las listas del cotizador (cotización, oportunidad, menús de Ventas y CRM)
están en [`models/interfaz.py`](../models/interfaz.py); la del contacto y los menús generales, en el módulo
`concesionarios`. El equipo de ventas se limpia para todos en `views/crm_team_view.xml`. Para volver a mostrar algo,
se saca de su lista. Es solo pantalla: los permisos no cambian.

**Menú de apps** ([`models/ir_ui_menu.py`](../models/ir_ui_menu.py)): a un externo no se le cargan Empleados, Ausencias, Sitio web, Tableros
ni Aplicaciones; al personal de Crucianelli, Ausencias solo si la gestiona (*Ausencias / Encargado* o más). Es solo
orden en pantalla: la protección son las reglas. Se ocultan en los dos lugares donde Odoo arma el menú: el cliente web
y las páginas del sitio (portal y tienda), que a un usuario interno le muestran el acceso a sus apps.

Lo que queda visible: los nombres y correos de trabajo de los usuarios internos, incluidos los de otros
concesionarios, y el directorio de empleados (`hr.employee.public`: nombre, puesto, departamento, jefe, celular de
trabajo), aunque sin la app en el menú. Odoo lo lee para la tarjeta del vendedor y el autor de los mensajes, así que
bloquearlo puede romper esas pantallas; se resuelve con la base comercial aparte, sin Recursos Humanos.

Efecto conocido de la regla de reuniones: una búsqueda de mensajes **sin documento** (todos los mensajes que puede
leer) da error de acceso a un externo si hay mensajes en reuniones ajenas, porque Calendario las lee sin `sudo` al
filtrar. Falla cerrado (error, no datos) y las pantallas no la usan: el chatter, la bandeja de entrada y los
destacados buscan por documento o por destinatario.

Datos anteriores (migración 19.0.2.2.0): marca a los externos y asigna cada cliente a los concesionarios de sus
cotizaciones y oportunidades; el resto de los contactos queda solo para el personal. Tests:
[`tests/test_visibilidad_externos.py`](../tests/test_visibilidad_externos.py) (reglas, CUIT, formulario, análisis por CUIT) y [`tests/test_externos_rpc.py`](../tests/test_externos_rpc.py): entra
como cada concesionario con usuario y contraseña, llama por JSON-RPC a las vías del navegador (listas, autocompletar,
agrupar, abrir por id, chatter, análisis de ventas) y verifica que no aparezca nada del otro. No depende de cómo
estén escritas las reglas: si un cambio deja un hueco en alguna de esas vías, falla. También prueba canales, reuniones,
ausencias (si está instalada) y el menú de apps, con control del lado del personal.

### Nota de Venta

La pestaña *Información Nota de Venta* y su impresión son del personal de Crucianelli. Para un usuario externo:
la pestaña no está en la vista, las reglas `rule_externo_cotizador_bonificacion` y
`rule_externo_cotizador_nv_ajuste` no le devuelven ninguna bonificación ni ajuste, los totales de la Nota de
Venta le dan 0, y escribir esos campos o imprimirla da error de acceso. El anexo técnico sí lo puede completar
en los pedidos que edita. Los porcentajes de bonificación son datos de cada base: no van en el código, en los
datos del módulo ni en los tests.

La pestaña *Factura de Comisión* (issue #46) sí la ve el concesionario: carga el *Monto a Facturar a Cliente* y ve su
*Costo Concesionario con IVA* y la comisión. El costo lo calcula `_compute_nv_comision()` con `sudo()`, así que
sigue sin ver el desglose (ajustes, plan ni bonificación). La comisión nunca queda negativa
(`sale.order._check_nv_comision()`): lo controla al guardar el monto, la bonificación o los ajustes, al borrar un
ajuste y al cambiar el plan de pago.

## Las tres capas

1. **Permisos de acceso** ([`security/ir.model.access.csv`](../security/ir.model.access.csv)): los usuarios internos tienen solo lectura de la
   matriz (configuraciones, líneas, reglas, descripciones, plantillas de planes); el administrador, todo.
   El importador y Teamcenter solo son accesibles al administrador.
2. **Servicio RPC**: el del configurador no tiene tabla ni permisos propios; corre con los permisos del
   vendedor (lee la matriz, escribe en su cotización), así que no puede hacer nada que el vendedor no pueda.
3. **Menús y botones** con `groups=`: solo ocultan. Nunca son la única protección.

`sudo()` se usa solo después de validar y en puntos acotados: la tienda (lectura de la matriz para el
visitante, creación del lead y de la cotización web), el importador (crea productos, atributos y
categorías) y la creación de la variante de una configuración.

## El formulario público de solicitud

Es la única entrada sin sesión que escribe datos. Protecciones, en orden
([`controllers/main.py`](../controllers/main.py), `solicitar_cotizacion`):

| Capa | Contra qué | Dónde se configura |
|---|---|---|
| Token CSRF | Envíos desde otros sitios. | Estándar de Odoo. |
| Campo trampa (honeypot) | Bots que completan todos los campos. | — |
| Captcha (reCAPTCHA v3 / Turnstile) | Bots. | *Ajustes › Sitio web*. Sin captcha configurado la verificación pasa: los ajustes del cotizador lo avisan. |
| Token firmado del formulario | Bots sin JavaScript, envíos instantáneos, tokens viejos (más de 2 h). | *Tiempo mínimo para completar el formulario* (`cotizador.quote_min_seconds`). |
| Validación de datos | Solicitudes de un producto que no está publicado, sin contacto o con una configuración de otra máquina. | — |
| Límite por hora por usuario (portal) | Una cuenta del portal que pide cotizaciones en cadena. El personal interno no tiene límite. | `cotizador.quote_rate_limit_contact` (0 = sin límite). |
| Límites por hora (solo anónimos) | Abuso desde una IP o con un mismo email/teléfono. | `cotizador.quote_rate_limit_ip`, `cotizador.quote_rate_limit_contact` (0 = sin límite). |
| Escape de todo el texto | Inyección de HTML en el lead. | — |

- **Proxy inverso**: detrás de nginx/Apache Odoo debe arrancar con `--proxy-mode`; si no, todas las
  solicitudes parecen venir de la IP del proxy y el límite por IP bloquea a todos.
- El visitante anónimo no recibe enlaces a documentos: solo una página de confirmación.

## Pago online en modo "Solo cotización"

Se bloquean todas las entradas al pago de un carrito: páginas de checkout y de pago (redirigen a /shop),
*express checkout* y creación de la transacción (`/shop/payment/transaction/<id>`, dan error). El pago de
una cotización desde el portal lo decide el modo de aceptación (`_has_to_be_paid`).

## Datos externos

- **BCRA**: HTTPS con verificación del certificado; sin credenciales. Un error de la API se informa como
  error, nunca como "sin deudas".
- **Teamcenter**: los códigos se escriben con SQL **parametrizado** (nunca texto concatenado).

## Diagnóstico de errores de acceso

Los casos habituales (un líder que no ve una cotización, un concesionario que no encuentra un cliente, un empleado
marcado como externo) están resueltos paso a paso en
[Resolver problemas comunes](administracion/problemas.md#accesos) y
[Resolver problemas al cotizar](uso/problemas.md). Cómo se asigna cada nivel:
[Configurar concesionarios y niveles](administracion/usuarios.md).

## Ver también

- [Conceptos de Odoo › Grupos, permisos y reglas](odoo.md#grupos-permisos-de-acceso-y-reglas)
- [Operación técnica](operacion.md)

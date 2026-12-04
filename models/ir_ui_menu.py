"""@file
Menú de apps sin las que no se usan (issue #23).

- Usuarios externos (concesionarios): sin Empleados, Ausencias, Sitio web, Tableros ni Aplicaciones.
- Personal de Crucianelli: sin Ausencias, salvo quien la gestiona (*Ausencias / Encargado* o más).

Ocultar un menú solo ordena la pantalla: lo que un externo no puede leer lo deciden las reglas
(security/cotizador_security.xml y models/ir_rule.py). Los menús de módulos que no están instalados se ignoran.
"""
from odoo import api, models

## Apps que no ve un usuario externo.
MENUS_OCULTOS_EXTERNOS = (
    'hr.menu_hr_root',
    'hr_holidays.menu_hr_holidays_root',
    'website.menu_website_configuration',
    'spreadsheet_dashboard.spreadsheet_dashboard_menu_root',
    'base.menu_management',
)
## Ausencias: solo la ve quien tiene este grupo.
GRUPO_AUSENCIAS = 'hr_holidays.group_hr_holidays_user'
MENU_AUSENCIAS = 'hr_holidays.menu_hr_holidays_root'


class IrUiMenu(models.Model):
    """Menú (`ir.ui.menu`) con las apps ocultas según el usuario."""
    _inherit = 'ir.ui.menu'

    def _cotizador_menus_ocultos(self):
        """Apps que no se le muestran al usuario actual.

        @return Lista de xmlids de menús raíz.
        """
        user = self.env.user
        if user._cotizador_es_externo():
            return list(MENUS_OCULTOS_EXTERNOS)
        grupo = self.env.ref(GRUPO_AUSENCIAS, raise_if_not_found=False)
        if grupo and grupo not in user.all_group_ids:
            return [MENU_AUSENCIAS]
        return []

    def _load_menus_blacklist(self):
        """Menús que no se cargan en el cliente web: los de Odoo más las apps ocultas del usuario.

        Al no cargarse la raíz, tampoco se cargan sus submenús.

        @return Lista de ids de ir.ui.menu.
        """
        return super()._load_menus_blacklist() + self._cotizador_menus_ocultos_ids()

    def _cotizador_menus_ocultos_ids(self):
        """Ids de las apps ocultas del usuario actual que están instaladas.

        @return Lista de ids de ir.ui.menu.
        """
        menus = (self.env.ref(xmlid, raise_if_not_found=False) for xmlid in self._cotizador_menus_ocultos())
        return [menu.id for menu in menus if menu]

    @api.model
    def get_user_roots(self):
        """Apps del usuario, sin las ocultas.

        Las páginas del sitio web (portal, tienda) le arman a un usuario interno el menú de apps con esta lista y
        buscan cada app entre los menús cargados: si una app está acá pero no se cargó, la página da error 500.

        @return ir.ui.menu raíz visibles para el usuario.
        """
        ocultos = self._cotizador_menus_ocultos_ids()
        return super().get_user_roots().filtered(lambda menu: menu.id not in ocultos)

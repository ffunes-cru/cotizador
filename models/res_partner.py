"""@file
Contactos por concesionario: los usuarios externos (concesionarios) ven solo los clientes de su concesionario.

La visibilidad la deciden las reglas `rule_externo_*` (security/cotizador_security.xml) con el campo
`cotizador_concesionario_ids` del contacto comercial. Un cliente pasa a ser de un concesionario cuando:

- lo crea un usuario externo (queda en los concesionarios de ese usuario), o
- aparece en una cotización u oportunidad de ese concesionario (sale.order / crm.lead: _cotizador_compartir_cliente()).

Los usuarios internos de Crucianelli ven todos los contactos, como antes.

Un usuario externo no puede cargar dos veces el mismo CUIT en su concesionario (_cotizador_check_cuit_repetido()). Si
el CUIT es de un cliente de otro concesionario o de la base de Crucianelli, no se le avisa: carga su propia ficha, y
los reportes de Crucianelli agrupan por CUIT (models/sale_report.py).
"""
import re

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, ValidationError


def _solo_digitos(cuit):
    """CUIT sin guiones, espacios ni prefijo de país, para comparar.

    @param cuit Texto del CUIT (`vat`), o False.
    @return str con los dígitos ('' si no hay).
    """
    return re.sub(r'\D', '', cuit or '')


class ResPartner(models.Model):
    """Contacto (`res.partner`) con los concesionarios que lo ven."""
    _inherit = 'res.partner'

    cotizador_concesionario_ids = fields.Many2many(
        'crm.team', 'res_partner_cotizador_concesionario_rel', 'partner_id', 'team_id',
        string='Concesionarios',
        help='Concesionarios (equipos de ventas) cuyos usuarios externos ven este cliente y sus contactos. '
             'Se completa solo: con el concesionario de quien lo crea, si es externo, y con el de cada cotización u '
             'oportunidad en la que aparece. El personal de Crucianelli ve todos los contactos.',
    )

    def _compute_display_name(self):
        """Nombre del contacto; en el formato del desplegable, el de su empresa se lee con sudo.

        Con `formatted_display_name` (el desplegable de un campo de contacto, p. ej. Cliente en la cotización) Odoo
        lee `parent_id.name` con los permisos del usuario, mientras que el nombre común lo lee con sudo
        (_get_complete_name()). Un usuario externo que ve un contacto pero no su empresa (uno que cargó él, o el de un
        usuario interno, dentro de una empresa que no es de su concesionario) recibía un error de acceso al abrir el
        desplegable. Así ve, como en el nombre común, solo el nombre de la empresa al lado del contacto.
        """
        con_empresa = self.filtered(lambda p: p.env.context.get('formatted_display_name') and p.parent_id
                                    and not p.company_name)
        super(ResPartner, self - con_empresa)._compute_display_name()
        if con_empresa:
            super(ResPartner, con_empresa.sudo())._compute_display_name()

    def _cotizador_es_externo(self):
        """El usuario actual es externo y no corre con sudo.

        @return bool.
        """
        return not self.env.su and self.env.user._cotizador_es_externo()

    @api.model_create_multi
    def create(self, vals_list):
        """Crea contactos; los de un usuario externo quedan en sus concesionarios.

        @param vals_list Lista de diccionarios de valores.
        @return Los contactos creados.
        @throws AccessError Si un usuario externo indica a mano los concesionarios.
        """
        externo = self._cotizador_es_externo()
        if externo:
            if any('cotizador_concesionario_ids' in vals for vals in vals_list):
                raise AccessError(self.env._('Solo el personal de Crucianelli asigna los concesionarios de un cliente.'))
            # Un contacto hijo hereda los concesionarios de su empresa: la empresa tiene que ser visible para él
            self.browse([vals['parent_id'] for vals in vals_list if vals.get('parent_id')]).check_access('read')
        partners = super().create(vals_list)
        if externo:
            partners._cotizador_compartir_con(self.env.user._cotizador_concesionarios())
            partners._cotizador_check_cuit_repetido()
        return partners

    def write(self, vals):
        """Escribe; un usuario externo no puede cambiar los concesionarios de un cliente.

        @param vals Valores a escribir.
        @return True.
        @throws AccessError Si un usuario externo cambia los concesionarios, cuelga el contacto de una empresa que
                no puede ver o le cambia la empresa a un contacto que usa otro concesionario.
        @throws ValidationError Si un usuario externo pone un CUIT que su concesionario ya tiene cargado.
        """
        externo = self._cotizador_es_externo()
        if 'cotizador_concesionario_ids' in vals and externo:
            raise AccessError(self.env._('Solo el personal de Crucianelli asigna los concesionarios de un cliente.'))
        if externo and vals.get('parent_id'):
            # Como en create(): colgar un contacto de una empresa ajena le copiaba sus datos comerciales (CUIT)
            self.browse(vals['parent_id']).check_access('read')
        if externo and 'parent_id' in vals:
            self._cotizador_check_documentos_de_otros()
        res = super().write(vals)
        if 'vat' in vals and externo:
            self._cotizador_check_cuit_repetido()
        if 'parent_id' in vals:
            self._cotizador_compartir_con_sus_documentos()
        return res

    def _cotizador_documentos(self):
        """Cotizaciones y oportunidades donde aparecen estos contactos o sus contactos hijos (con sudo).

        @return (sale.order, crm.lead).
        """
        contactos = self.sudo().search([('id', 'child_of', self.ids)])
        ordenes = self.env['sale.order'].sudo().search([
            '|', '|', ('partner_id', 'in', contactos.ids), ('partner_invoice_id', 'in', contactos.ids),
            ('partner_shipping_id', 'in', contactos.ids)])
        return ordenes, self.env['crm.lead'].sudo().search([('partner_id', 'in', contactos.ids)])

    def _cotizador_check_documentos_de_otros(self):
        """Un usuario externo no cambia la empresa de un contacto que usa otro concesionario.

        Cambiar la empresa cambia a quién está compartido el contacto: el otro concesionario perdería el cliente de su
        cotización, o habría que compartirle la empresa nueva (lo que hace un concesionario le mostraría algo al
        otro). Ese cambio lo hace el personal de Crucianelli (lo encontró la prueba de propiedades de visibilidad).

        @throws AccessError Si algún contacto (o un hijo) está en una cotización u oportunidad de otro equipo.
        """
        propios = self.env.user._cotizador_concesionarios()
        ordenes, oportunidades = self._cotizador_documentos()
        if (ordenes.team_id | oportunidades.team_id) - propios:
            raise AccessError(self.env._(
                'Este contacto se usa en cotizaciones u oportunidades de otro concesionario: el cambio de empresa lo '
                'hace el personal de Crucianelli.'))

    def _cotizador_compartir_con_sus_documentos(self):
        """Comparte de nuevo los contactos que cambiaron de empresa con los concesionarios de las cotizaciones y
        oportunidades donde aparecen (ellos y sus contactos hijos).

        Se comparte la empresa (el contacto comercial): al cambiar de empresa, un contacto deja de heredar a quién
        estaba compartida la anterior, y el concesionario de una cotización suya se quedaba con un cliente que no
        podía ver (lo encontró la prueba de propiedades de visibilidad). Un externo solo llega acá con contactos de
        documentos de su concesionario (_cotizador_check_documentos_de_otros()): lo que comparte es de los suyos. Es lo mismo que pasa al poner el contacto en
        la cotización (sale.order._cotizador_compartir_cliente()). Con sudo: quien cambia la empresa puede no leer
        esos documentos.
        """
        ordenes, oportunidades = self._cotizador_documentos()
        ordenes._cotizador_compartir_cliente()
        oportunidades._cotizador_compartir_cliente()

    def _cotizador_check_cuit_repetido(self):
        """Un usuario externo no carga dos veces el mismo CUIT en su concesionario.

        Solo compara con los clientes de sus concesionarios, que ya puede ver: no revela si el CUIT existe en otro
        concesionario o en la base de Crucianelli. Los contactos hijos no cuentan (copian el CUIT de su empresa).

        @throws ValidationError Con el cliente que ya tiene ese CUIT.
        """
        equipos = self.env.user._cotizador_concesionarios()
        nuevos = self.filtered(lambda p: not p.parent_id and _solo_digitos(p.vat))
        if not equipos or not nuevos:
            return
        existentes = self.sudo().search_fetch([
            ('id', 'not in', nuevos.ids), ('parent_id', '=', False), ('vat', '!=', False),
            ('cotizador_concesionario_ids', 'in', equipos.ids)], ['name', 'vat'])
        por_cuit = {_solo_digitos(p.vat): p for p in existentes}
        for partner in nuevos:
            repetido = por_cuit.get(_solo_digitos(partner.vat))
            if repetido:
                raise ValidationError(self.env._(
                    'Tu concesionario ya tiene un cliente con el CUIT %(cuit)s: «%(cliente)s». Buscalo y usá ese.',
                    cuit=partner.vat, cliente=repetido.name))
            por_cuit[_solo_digitos(partner.vat)] = partner

    def _cotizador_compartir_con(self, equipos):
        """Agrega concesionarios al contacto comercial de cada contacto (sus contactos hijos los heredan).

        Un usuario externo solo comparte contactos que ya puede leer: Odoo no verifica la lectura al escribir un
        many2one (p. ej. el cliente de una cotización por RPC), y sin este control podría quedarse con cualquiera.
        La cotización lo controla además antes de escribir (sale.order._cotizador_check_enlaces()), porque su
        sincronización con el CRM comparte el cliente con sudo.

        @param equipos crm.team a agregar.
        @throws AccessError Si un usuario externo comparte un contacto que no puede leer.
        """
        if not equipos or not self:
            return
        if self._cotizador_es_externo():
            self.check_access('read')
        for partner in self.commercial_partner_id:
            faltan = equipos - partner.sudo().cotizador_concesionario_ids
            if faltan:
                partner.sudo().write({'cotizador_concesionario_ids': [Command.link(t.id) for t in faltan]})

    @api.model
    def _cotizador_compartir_existentes(self):
        """Datos anteriores a la regla: cada cliente pasa a los concesionarios de sus cotizaciones y oportunidades.

        El resto de los contactos queda solo para el personal de Crucianelli. Lo usa la migración 19.0.2.2.0.

        @return Cantidad de clientes que quedaron con algún concesionario.
        """
        pares = set()
        for model in ('sale.order', 'crm.lead'):
            records = self.env[model].sudo().with_context(active_test=False).search(
                [('partner_id', '!=', False), ('team_id', '!=', False)])
            pares |= {(r.partner_id.commercial_partner_id.id, r.team_id.id) for r in records}
        Team = self.env['crm.team'].sudo()
        clientes = self.sudo().browse()
        for partner_id, team_id in pares:
            partner = self.sudo().browse(partner_id)
            partner._cotizador_compartir_con(Team.browse(team_id))
            clientes |= partner
        return len(clientes)

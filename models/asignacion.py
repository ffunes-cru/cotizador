"""@file
Equipo y vendedor de cotizaciones y oportunidades: un usuario externo solo elige los de su concesionario.

El servidor lo controla al guardar (res.users._cotizador_check_asignacion()); acá se filtran los desplegables para
que no se puedan ni elegir. El dominio excluye (`not in`) en vez de incluir: para el personal la lista queda vacía y
el desplegable, como siempre.
"""
from odoo import api, fields, models


class CotizadorAsignacionMixin(models.AbstractModel):
    """Equipos y vendedores que el usuario actual no puede asignar (`cotizador.asignacion.mixin`)."""
    _name = 'cotizador.asignacion.mixin'
    _description = 'Equipo y vendedor asignables (Cotizador)'

    cotizador_equipo_vedado_ids = fields.Many2many(
        'crm.team', compute='_compute_cotizador_vedados', string='Equipos que no puede asignar')
    cotizador_vendedor_vedado_ids = fields.Many2many(
        'res.users', compute='_compute_cotizador_vedados', string='Vendedores que no puede asignar')

    @api.depends_context('uid')
    def _compute_cotizador_vedados(self):
        """Para un usuario externo, los equipos y vendedores internos que no son de su concesionario; para el personal,
        ninguno."""
        equipos = vendedores = None
        if self.env['res.partner']._cotizador_es_externo():
            propios, suyos = self.env.user._cotizador_asignables()
            equipos = self.env['crm.team'].sudo().search([('id', 'not in', propios.ids)])
            vendedores = self.env['res.users'].sudo().search([('share', '=', False), ('id', 'not in', suyos.ids)])
        for registro in self:
            registro.cotizador_equipo_vedado_ids = equipos or False
            registro.cotizador_vendedor_vedado_ids = vendedores or False

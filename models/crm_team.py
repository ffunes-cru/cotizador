"""@file
Equipo de ventas del concesionario, con su supervisor de zona (niveles de usuario, issue #1).

El concesionario es la empresa (`res.partner`, módulo `concesionarios`), que tiene su equipo de ventas. Las
reglas de acceso del cotizador miran el equipo: su líder (`user_id`) es el usuario administrador del
concesionario, sus miembros los vendedores y `cotizador_supervisor_id` el supervisor de zona.
"""
import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class CrmTeam(models.Model):
    """Equipo de ventas (`crm.team`) con el supervisor de zona que usan las reglas del cotizador.

    El supervisor es un dato del concesionario: en el equipo de un concesionario se lee de la empresa
    (`res.partner.concesionario_supervisor_id`) y cambiarlo acá lo cambia allá. Un equipo interno (sin
    concesionario) guarda el suyo. La zona son los equipos con el mismo supervisor.
    """
    _inherit = 'crm.team'

    cotizador_supervisor_id = fields.Many2one(
        'res.users', string='Supervisor de Zona', tracking=True, check_company=True,
        domain=[('share', '=', False)],
        compute='_compute_cotizador_supervisor_id', inverse='_inverse_cotizador_supervisor_id',
        store=True, readonly=False,
        help='Usuario con el nivel Supervisor de Zona que ve, en solo lectura, las cotizaciones y '
             'oportunidades de este concesionario. En el equipo de un concesionario es el supervisor de la empresa.',
    )

    @api.depends('concesionario_id.concesionario_supervisor_id')
    def _compute_cotizador_supervisor_id(self):
        """El equipo de un concesionario toma el supervisor de la empresa; un equipo interno conserva el suyo."""
        for team in self:
            if team.concesionario_id:
                team.cotizador_supervisor_id = team.concesionario_id.concesionario_supervisor_id
            else:
                team.cotizador_supervisor_id = team.cotizador_supervisor_id

    def _inverse_cotizador_supervisor_id(self):
        """Cambiar el supervisor en el equipo de un concesionario lo cambia en la empresa (con sudo: quien edita
        el equipo no necesita ser Administrador de Concesionarios)."""
        for team in self.filtered('concesionario_id'):
            empresa = team.concesionario_id.sudo()
            if empresa.concesionario_supervisor_id != team.cotizador_supervisor_id:
                empresa.concesionario_supervisor_id = team.cotizador_supervisor_id

    @api.model
    def _cotizador_enlazar_concesionarios(self):
        """Enlaza con su empresa los equipos de concesionarios cargados antes del módulo `concesionarios`.

        La empresa de un equipo es la del contacto de su líder, si ese contacto cuelga de una empresa que no es
        una compañía propia. La empresa queda marcada como concesionario con este equipo y el supervisor que
        tenía el equipo. Si la empresa ya tenía un equipo automático sin uso (creado al marcarla, p. ej. por la
        migración de posventa), se reemplaza por este; si ese equipo ya se usa, no se toca nada y se avisa en el log.

        Lo usa la migración 19.0.2.6.0.

        @return Cantidad de equipos enlazados.
        """
        propias = self.env['res.company'].sudo().search([]).partner_id
        enlazados = 0
        for team in self.sudo().with_context(active_test=False).search(
                [('concesionario_id', '=', False), ('user_id', '!=', False)]):
            empresa = team.user_id.partner_id.commercial_partner_id
            if empresa == team.user_id.partner_id or empresa in propias or not empresa.is_company:
                continue
            otros = empresa.concesionario_equipo_ids
            if otros and not otros._cotizador_sin_uso():
                _logger.warning("Cotizador: el equipo %s no se enlaza con %s, que ya tiene un equipo en uso",
                                team.name, empresa.name)
                continue
            supervisor = team.cotizador_supervisor_id
            otros.unlink()
            team.concesionario_id = empresa
            empresa.write({
                'es_concesionario': True,
                'concesionario_supervisor_id': (empresa.concesionario_supervisor_id or supervisor).id,
            })
            # Los usuarios de la empresa que estaban solo en el equipo automático pasan a este
            (empresa | empresa.child_ids).user_ids._concesionario_sumar_al_equipo()
            enlazados += 1
        return enlazados

    def _cotizador_sin_uso(self):
        """Los equipos no tienen líder, cotizaciones ni oportunidades (equipos automáticos recién creados).

        Los miembros no cuentan: al marcar la empresa, sus usuarios internos se suman solos al equipo automático.

        @return bool.
        """
        return not (
            self.user_id
            or self.env['sale.order'].sudo().search_count([('team_id', 'in', self.ids)], limit=1)
            or self.env['crm.lead'].sudo().with_context(active_test=False).search_count(
                [('team_id', 'in', self.ids)], limit=1))

"""19.0.2.6.0: el concesionario es la empresa (módulo `concesionarios`).

Los equipos de ventas de concesionarios que ya existían se enlazan con la empresa del contacto de su líder, que
queda marcada como concesionario con el supervisor de zona del equipo (crm.team._cotizador_enlazar_concesionarios()).
Los equipos cuyo líder no cuelga de una empresa quedan como equipos internos: se enlazan a mano desde el equipo.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    enlazados = env['crm.team']._cotizador_enlazar_concesionarios()
    _logger.info("Cotizador: %s equipo(s) de ventas enlazados con su concesionario", enlazados)

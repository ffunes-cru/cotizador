"""19.0.2.11.0: los usuarios internos que ya existían entran al menú de apps, no a Conversaciones (issue #55).

Se activa *Redirect to Home* de web_responsive a los que no tienen acción inicial
(res.users._cotizador_inicio_en_apps()). Después cada uno se puede apagar en su usuario.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    usuarios = env['res.users'].search([('share', '=', False)])._cotizador_inicio_en_apps()
    _logger.info("Cotizador: %s usuario(s) entran al menú de apps", len(usuarios))

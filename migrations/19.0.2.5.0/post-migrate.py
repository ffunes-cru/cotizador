"""19.0.2.5.0: producto de servicio en las líneas de descuento, recargo y equipo usado (issue #5).

Sin producto, la restricción `sale_order_line_accountable_required_fields` rechaza duplicar la cotización.
Las líneas que ya existen se completan con el producto de su tipo, sin tocar nombre, importe ni impuestos.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

PRODUCTO_POR_CAMPO = {
    'is_descuento': 'cotizador.product_ajuste_descuento',
    'is_recargo': 'cotizador.product_ajuste_recargo',
    'is_equipo_usado': 'cotizador.product_ajuste_usado',
}


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for campo, xmlid in PRODUCTO_POR_CAMPO.items():
        producto = env.ref(xmlid)
        # SQL directo: write() recalcularía nombre, impuestos y precio de la línea.
        cr.execute(
            f"UPDATE sale_order_line SET product_id = %s, product_uom_id = COALESCE(product_uom_id, %s) "
            f"WHERE {campo} AND product_id IS NULL AND display_type IS NULL",
            (producto.id, producto.uom_id.id))
        _logger.info("Cotizador: %s línea(s) de %s con producto asignado", cr.rowcount, campo)

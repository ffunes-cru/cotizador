"""19.0.2.10.0: campos que se sacaron de las vistas (issues #45 y #47).

`sale.order.nv_total_plan` ya no existe (la Nota de Venta va en cascada, el plan queda adentro) y
`lider_equipo_id` pasó a `concesionario_id` en la cotización y en la oportunidad. Al actualizar, Odoo valida cada
vista nueva junto con las vistas heredadas que todavía tiene guardadas; si una de esas usa un campo que ya no
existe, la actualización falla antes de llegar a cargarla. Acá se cambian esos nombres en las vistas guardadas del
módulo por campos que existen; enseguida Odoo las reemplaza por las del XML.
"""
import logging

_logger = logging.getLogger(__name__)

## Campo que ya no existe → campo que lo reemplaza en las vistas guardadas.
RENOMBRES = (('nv_total_plan', 'nv_total'), ('lider_equipo_id', 'concesionario_id'))


def migrate(cr, version):
    for viejo, nuevo in RENOMBRES:
        cr.execute("""
            UPDATE ir_ui_view v
               SET arch_db = replace(v.arch_db::text, %s, %s)::jsonb
              FROM ir_model_data d
             WHERE d.model = 'ir.ui.view' AND d.res_id = v.id AND d.module = 'cotizador'
               AND v.arch_db::text LIKE %s
        """, (viejo, nuevo, f'%{viejo}%'))
        _logger.info("Cotizador: %s vista(s) guardadas pasan de %s a %s", cr.rowcount, viejo, nuevo)

from unittest.mock import patch

from odoo.tests import HttpCase, tagged

from odoo.addons.cotizador.models import sale_order_inherit

from .common import MATRIX_CSV, find_config, import_matrix


@tagged('post_install', '-at_install')
class TestTours(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import_matrix(cls.env, MATRIX_CSV)
        cls.template = cls.env.ref('cotizador_import.modelo_pionera')
        cls.env['ir.config_parameter'].sudo().set_param('cotizador.quote_min_seconds', 0)

    def test_configurator_tour(self):
        order = self.env['sale.order'].create({'partner_id': self.env['res.partner'].create({'name': 'Cliente Tour'}).id})
        self.start_tour(f'/odoo/sales/{order.id}', 'cotizador_configurator_tour', login='admin')
        self.assertEqual(order.order_line.filtered('display_type').mapped('cotizador_section'), ['maquina', 'equipamiento'])
        self.assertEqual(sorted(order.order_line.product_id.mapped('name')), ['Kit Grueso', 'Monitor', 'Pionera'])

    def test_editar_tour(self):
        config = find_config(self.env, 'Pionera', '16 Lineas', '52 cm')
        lines = {line.product_id.name: line for line in config.accessory_line_ids}
        order = self.env['sale.order'].create({'partner_id': self.env['res.partner'].create({'name': 'Cliente Tour'}).id})
        self.env['cotizador.configurator.service'].confirm_configuration(
            order.id, config.id, (lines['Monitor'] | lines['Kit Grueso']).ids)
        self.start_tour(f'/odoo/sales/{order.id}', 'cotizador_editar_tour', login='admin')
        self.assertEqual(sorted(order.order_line.product_id.mapped('name')), ['Kit Mixto', 'Monitor', 'Pionera'])
        self.assertEqual(len(order.order_line.filtered('display_type')), 2)

    def test_bcra_alerta_tour(self):
        Partner = self.env['res.partner']
        order = self.env['sale.order'].create({'partner_id': Partner.create({'name': 'Cliente Tour'}).id})
        Partner.create({'name': 'Deudor Tour', 'vat': '20123456789'})
        respuesta = {'success': True, 'tiene_deuda': True,
                     'mensaje_resumen': "El cliente registra una deuda total de $ 10.000,00 (2 - Con Seguimiento Especial)."}
        with patch.object(sale_order_inherit, 'consultar_bcra_completo', return_value=respuesta) as consulta:
            self.start_tour(f'/odoo/sales/{order.id}', 'cotizador_bcra_alerta_tour', login='admin')
        consulta.assert_called_once_with('20123456789')  # no se consulta al abrir, solo al cambiar el cliente

    def test_website_quote_tour(self):
        self.template.write({'sale_ok': True, 'is_published': True})
        self.start_tour(self.template.website_url, 'cotizador_website_quote_tour', login=None)
        lead = self.env['crm.lead'].search([('email_from', '=', 'tour@example.com')])
        self.assertEqual(lead.cotizador_config_id, find_config(self.env, 'Pionera', '16 Lineas', '52 cm'))

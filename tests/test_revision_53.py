"""@file
Regresiones de lo que encontraron la revisión de código y las pruebas de propiedades (issue #53): un test por
hallazgo, con el caso mínimo. Las pruebas de propiedades (tests/test_prop_*.py) los buscan en general; estos
dicen exactamente qué se rompió si vuelven.
"""
from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from .common import HEADER, MATRIX_CSV, CotizadorCase


@tagged('post_install', '-at_install')
class TestRevision53(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._import(MATRIX_CSV)
        cls.config = cls._config('Pionera', '16 Lineas', '52 cm')
        cls.iva = cls.env['account.tax'].create({'name': 'IVA 10,5', 'amount': 10.5, 'type_tax_use': 'sale'})
        cls.env.company.cotizador_tax_id = cls.iva
        cls.bonificacion = cls.env['cotizador.bonificacion'].create({'name': 'Bonificación 5', 'porcentaje': 5})
        cls.plan = cls.env['cotizador.plan.pago.template'].create({
            'name': 'Cheques', 'tipo': 'cheques', 'line_ids': [Command.create({'plan_cheques': '30', 'descuento': -5})]})

        def usuario(login, *grupos):
            return new_test_user(cls.env, login=login, groups=','.join(('base.group_user',) + grupos))

        cls.vendedor_a = usuario('vendedor@conce-a53.com.ar', 'sales_team.group_sale_salesman')
        cls.vendedor_b = usuario('vendedor@conce-b53.com.ar', 'sales_team.group_sale_salesman')
        cls.supervisor = usuario('supervisor53@crucianelli.com', 'cotizador.group_supervisor_zona')
        Team = cls.env['crm.team']
        cls.equipo_a = Team.create({'name': 'Conce A', 'member_ids': [Command.set(cls.vendedor_a.ids)],
                                    'cotizador_supervisor_id': cls.supervisor.id})
        cls.equipo_b = Team.create({'name': 'Conce B', 'member_ids': [Command.set(cls.vendedor_b.ids)]})
        cls.ajeno = cls.env['res.partner'].create({'name': 'Empresa ajena', 'is_company': True, 'vat': '30712345671',
                                                   'street': 'Calle 1', 'phone': '000'})

    def _cotizacion(self, **vals):
        order = self._order(**vals)
        self.env['cotizador.configurator.service'].confirm_configuration(
            order.id, self.config.id, self.config._get_default_accessory_lines().ids)
        return order

    # --- Revisión de código ----------------------------------------------------------------------------------

    def test_externo_no_lee_contactos_ajenos_por_las_direcciones(self):
        """Hallazgo 1: un externo no pone un contacto que no ve como dirección de facturación o de entrega."""
        propio = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente A'})
        order = self.env['sale.order'].with_user(self.vendedor_a).create({'partner_id': propio.id})
        for campo in ('partner_invoice_id', 'partner_shipping_id'):
            with self.assertRaises(AccessError, msg=campo):
                order.write({campo: self.ajeno.id})
        contacto = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Contacto A'})
        with self.assertRaises(AccessError):
            contacto.write({'parent_id': self.ajeno.id, 'type': 'other'})
        self.assertFalse(contacto.vat)

    def test_externo_no_crea_pedidos_con_la_nota_de_venta(self):
        """Hallazgo 2: la bonificación y el monto a facturar no se ponen al crear el pedido."""
        propio = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente A'})
        Order = self.env['sale.order'].with_user(self.vendedor_a)
        with self.assertRaises(AccessError):
            Order.create({'partner_id': propio.id, 'nv_bonificacion_id': self.bonificacion.id})
        with self.assertRaises(UserError):
            Order.create({'partner_id': propio.id, 'nv_monto_cliente': 1000})
        with self.assertRaises(UserError):
            self._order(nv_bonificacion_id=self.bonificacion.id)

    def test_comision_negativa_al_reconfirmar_o_cambiar_la_bonificacion(self):
        """Hallazgo 3: reconfirmar con otro precio o bajar el porcentaje de la bonificación no dejan la comisión
        negativa."""
        order = self._cotizacion()
        order.action_confirm()
        order.nv_bonificacion_id = self.bonificacion
        order.nv_monto_cliente = order.nv_costo_con_iva
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            self.bonificacion.porcentaje = 1
        order.with_context(disable_cancel_warning=True).action_cancel()
        order.action_draft()
        maquina = order.order_line.filtered(lambda l: l.product_id.product_tmpl_id == self.config.modelo_id)
        maquina.price_unit *= 1.1
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            order.action_confirm()

    def test_supervisor_no_modifica_oportunidades_que_solo_lee(self):
        """Hallazgo 4: enlazar una oportunidad pide poder modificarla."""
        lead = self.env['crm.lead'].create({'name': 'De A', 'type': 'opportunity', 'user_id': self.vendedor_a.id,
                                            'team_id': self.equipo_a.id})
        self.assertTrue(lead.with_user(self.supervisor).read(['name']))
        cliente = self.env['res.partner'].create({'name': 'Cliente del supervisor'})
        Order = self.env['sale.order'].with_user(self.supervisor)
        with self.assertRaises(AccessError):
            Order.create({'partner_id': cliente.id, 'opportunity_id': lead.id})
        self.assertEqual(lead.user_id, self.vendedor_a)

    def test_externo_no_manda_la_cotizacion_a_otro_concesionario(self):
        """Hallazgo 5 y su variante: ni al equipo ni a un vendedor de otro concesionario."""
        propio = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente A'})
        order = self.env['sale.order'].with_user(self.vendedor_a).create({'partner_id': propio.id})
        with self.assertRaises(AccessError):
            order.write({'team_id': self.equipo_b.id})
        with self.assertRaises(AccessError):
            order.write({'user_id': self.vendedor_b.id})
        self.assertFalse(propio.with_user(self.vendedor_b).search_count([('id', '=', propio.id)]))

    # --- Pruebas de propiedades ------------------------------------------------------------------------------

    def test_habilitante_de_un_grupo_no_habilita_otro(self):
        """Importador: `:et` no marca habilitante, y habilitante de un grupo que depende de otro es un error."""
        csv = HEADER + ("Prop53,BASE,1000,,,,,,16 Lineas,52 cm\n"
                        "Prop53,ESTANDAR,,Acc 1,0,,E1:e|E2:et|I1:i,,,\n")
        self.assertTrue(self._wizard(csv).has_errors, 'ESTANDAR de una inclusión sin habilitante')
        csv = HEADER + ("Prop53,BASE,1000,,,,,,16 Lineas,52 cm\n"
                        "Prop53,OPCIONAL,,Acc 1,0,,I1:it|I2:i,,,\n"
                        "Prop53,OPCIONAL,,Acc 2,0,,I2:it,,,\n")
        asistente = self._wizard(csv)
        self.assertTrue(asistente.has_errors)
        self.assertIn('no puede ser las dos cosas', asistente.analysis_summary)

    def test_grupo_exento_una_sola_linea(self):
        """Cotización: con un producto exento, el plan y los descuentos tienen una línea exenta, no una por cambio."""
        order = self._cotizacion()
        repuesto = self.env['product.product'].create({'name': 'Repuesto'})
        order.write({'order_line': [Command.create({'product_id': repuesto.id, 'price_unit': 10,
                                                     'tax_ids': [Command.clear()]})]})
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        for _vuelta in range(3):
            order.order_line.filtered(lambda l: l.product_id == repuesto).product_uom_qty += 1
        plan = order.order_line.filtered(lambda l: l.is_plan_pago and not l.display_type)
        self.assertEqual(sorted(len(line.tax_ids) for line in plan), [0, 1])

    def test_ingreso_esperado_al_elegir_el_plan_confirmado(self):
        """CRM: elegir el plan de pago en el pedido confirmado pone al día la oportunidad."""
        order = self._cotizacion()
        order.action_confirm()
        lead = order.opportunity_id
        self.assertTrue(lead)
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        esperado = order.currency_id._convert(order.amount_total, lead.company_currency, order.company_id,
                                              order.date_order)
        self.assertAlmostEqual(lead.expected_revenue, esperado)

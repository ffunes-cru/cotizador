"""@file
Nota de Venta (issue #27): cálculo aparte del pedido, bonificación configurable, plan de pago y anexo técnico
en el pedido confirmado, impresión y permisos de los usuarios externos."""
from lxml import html as lxml_html

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from ..models.nota_venta import formato_porcentaje
from .common import MATRIX_CSV, CotizadorCase


@tagged('post_install', '-at_install')
class TestNotaVenta(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        """Matriz de ejemplo, IVA 10,5 % y una bonificación de prueba (los porcentajes reales se cargan en la base)."""
        super().setUpClass()
        cls._import(MATRIX_CSV)
        cls.config = cls._config('Pionera', '16 Lineas', '52 cm')
        cls.tax = cls.env['account.tax'].create({'name': 'IVA 10,5', 'amount': 10.5, 'type_tax_use': 'sale'})
        cls.env.company.cotizador_tax_id = cls.tax
        cls.bonificacion = cls.env['cotizador.bonificacion'].create({'name': 'Bonificación de prueba', 'porcentaje': 5})
        cls.plan = cls.env['cotizador.plan.pago.template'].create({
            'name': 'Cheques', 'tipo': 'cheques',
            'line_ids': [Command.create({'plan_cheques': '30-60-90', 'descuento': -5})],
        })

    def _cotizacion(self, **vals):
        """@param vals Valores de la cotización.
        @return Cotización con la Pionera y su equipamiento estándar (neto 1150)."""
        order = self._order(**vals)
        self.env['cotizador.configurator.service'].confirm_configuration(
            order.id, self.config.id, self.config._get_default_accessory_lines().ids)
        return order

    def _pedido(self, **vals):
        """@param vals Valores de la cotización.
        @return Pedido confirmado."""
        order = self._cotizacion(**vals)
        order.action_confirm()
        return order

    def test_se_completa_con_el_pedido_confirmado(self):
        order = self._cotizacion()
        with self.assertRaises(UserError):
            order.nv_bonificacion_id = self.bonificacion
        with self.assertRaises(UserError):
            order.action_imprimir_nota_venta()
        order.action_confirm()
        order.nv_bonificacion_id = self.bonificacion
        self.assertEqual(order.nv_numero, f"NV {''.join(c for c in order.name if c.isdigit())}")

    def test_calculo_en_cascada(self):
        """Cascada (issue #45): porcentajes en el orden de la lista, montos fijos al final, después la
        bonificación. El pedido del cliente no cambia."""
        order = self._pedido()
        total, lineas = order.amount_total, len(order.order_line)
        order.write({
            'nv_bonificacion_id': self.bonificacion.id,
            'nv_ajuste_ids': [  # el flete está primero en la lista, pero un monto fijo va al final
                Command.create({'name': 'Flete', 'tipo': 'recargo', 'tipo_calculo': 'monto', 'monto': 20, 'sequence': 1}),
                Command.create({'name': 'Descuento por volumen', 'tipo': 'descuento', 'porcentaje': 10, 'sequence': 2}),
                Command.create({'name': 'Pronto pago', 'tipo': 'descuento', 'porcentaje': 4, 'sequence': 3}),
            ],
        })
        flete, volumen, pronto_pago = order.nv_ajuste_ids
        self.assertEqual(order._nv_ajustes_en_orden(), volumen | pronto_pago | flete)
        self.assertAlmostEqual(order.nv_precio_lista, 1150.0)
        self.assertAlmostEqual(volumen.importe, -115.0)  # 10 % de 1150
        self.assertAlmostEqual(pronto_pago.importe, -41.4)  # 4 % de 1035, no de la lista
        self.assertAlmostEqual(flete.importe, 20.0)
        self.assertAlmostEqual(order.nv_importe_ajustes, -136.4)
        self.assertAlmostEqual(order.nv_importe_plan, 0.0)
        self.assertAlmostEqual(order.nv_importe_bonificacion, -50.68)  # 5 % de 1013,60
        self.assertAlmostEqual(order.nv_neto, 962.92)  # Sub Total Costo Concesionario
        self.assertAlmostEqual(order.nv_iva, 101.11)  # 10,5 % en la misma proporción que el neto
        self.assertAlmostEqual(order.nv_total, 1064.03)
        self.assertAlmostEqual(order.amount_total, total)
        self.assertEqual(len(order.order_line), lineas)

        # Reordenar la lista cambia la cascada de los porcentajes, no el resultado de un monto fijo
        pronto_pago.sequence = 0
        self.assertAlmostEqual(pronto_pago.importe, -46.0)  # 4 % de 1150
        self.assertAlmostEqual(volumen.importe, -110.4)  # 10 % de 1104

    def test_plan_de_pago_en_el_pedido_confirmado(self):
        """La condición de pago es el plan del pedido: se elige y se cambia después de confirmar."""
        order = self._pedido()
        self.assertFalse(order.nv_plan)
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        self.assertIn('30-60-90', order.nv_plan)
        self.assertAlmostEqual(order.nv_plan_pct, -5.0)
        self.assertAlmostEqual(order.amount_plan_pago, -57.5)  # 5 % de 1150: el plan sí es del pedido
        order.nv_bonificacion_id = self.bonificacion
        # El plan entra en la cascada, antes de la bonificación (issue #45)
        round_ = order.currency_id.round
        self.assertAlmostEqual(order.nv_importe_plan, -57.5)
        self.assertAlmostEqual(order.nv_importe_bonificacion, -round_(1092.5 * 0.05))
        self.assertAlmostEqual(order.nv_neto, 1092.5 + order.nv_importe_bonificacion)
        self.assertAlmostEqual(order.nv_total, order.nv_neto + order.nv_iva)
        order.action_nv_quitar_plan()
        self.assertFalse(order.nv_plan)
        self.assertAlmostEqual(order.amount_plan_pago, 0.0)

    def test_imprimir_exige_plan_y_bonificacion(self):
        order = self._pedido()
        with self.assertRaisesRegex(UserError, 'condición de pago.*bonificación'):
            order.action_imprimir_nota_venta()
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        order.nv_bonificacion_id = self.bonificacion
        self.assertTrue(order.action_imprimir_nota_venta())
        Report = self.env['ir.actions.report']
        nota = Report._render_qweb_html('cotizador.report_nota_venta_document', order.ids)[0].decode()
        self.assertIn(order.nv_numero, nota)
        self.assertIn('Bonificación de prueba (5%)', ' '.join(lxml_html.fromstring(nota).text_content().split()))
        self.assertIn('Plan de Pago Seleccionado', nota)
        # La cotización del cliente no muestra nada de la Nota de Venta
        cotizacion = Report._render_qweb_html('cotizador.report_cotizacion_planes_document', order.ids)[0].decode()
        self.assertNotIn('Bonificación', cotizacion)

    def test_formato_porcentaje(self):
        for valor, texto in ((5, '5%'), (2.5, '2,5%'), (-5, '-5%'), (12.346, '12,35%'), (0, '0%'), (-0.001, '0%')):
            self.assertEqual(formato_porcentaje(valor), texto)

    def test_muestra_los_porcentajes(self):
        """Los porcentajes aplicados se ven al cargarla y al imprimirla; un monto fijo no tiene (issue #44)."""
        order = self._pedido()
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        order.write({
            'nv_bonificacion_id': self.bonificacion.id,
            'nv_ajuste_ids': [
                Command.create({'name': 'Descuento por volumen', 'tipo': 'descuento', 'porcentaje': 2.5}),
                Command.create({'name': 'Flete', 'tipo': 'recargo', 'tipo_calculo': 'monto', 'monto': 20}),
            ],
        })
        volumen, flete = order.nv_ajuste_ids
        self.assertEqual((volumen.porcentaje_texto, flete.porcentaje_texto), ('2,5%', False))
        self.assertEqual((order.nv_bonificacion_pct_texto, order.nv_plan_pct_texto), ('5%', '-5%'))

        contenido = self.env['ir.actions.report']._render_qweb_html(
            'cotizador.report_nota_venta_document', order.ids)[0]
        nota = ' '.join(lxml_html.fromstring(contenido).text_content().split())  # el texto que se lee
        self.assertEqual(nota.count('Descuento por volumen (2,5%)'), 2)  # en el detalle y en los totales
        self.assertEqual(nota.count('(5%)'), 2)  # la bonificación, en los dos lugares
        self.assertNotIn('Flete (', nota)
        self.assertIn('Plan de Pago (-5%)', nota)  # el plan, en la cascada
        self.assertIn('SUB TOTAL COSTO CONCESIONARIO', nota)

    def test_los_externos_no_ven_ni_escriben_la_nota_de_venta(self):
        externo = new_test_user(self.env, login='vendedor@conce-nv.com.ar', groups='sales_team.group_sale_salesman')
        self.assertTrue(externo._cotizador_es_externo())
        order = self._pedido(user_id=externo.id)
        order.nv_bonificacion_id = self.bonificacion
        como_externo = order.with_user(externo)
        self.assertFalse(self.env['cotizador.bonificacion'].with_user(externo).search([]))
        self.assertEqual(como_externo.nv_total, 0.0)
        with self.assertRaises(AccessError):
            como_externo.write({'nv_bonificacion_id': False})
        with self.assertRaises(AccessError):
            como_externo.action_imprimir_nota_venta()
        vista = self.env['sale.order'].with_user(externo).get_view(self.env.ref('sale.view_order_form').id, 'form')['arch']
        self.assertNotIn('cotizador_nota_venta', vista)
        self.assertIn('cotizador_anexo_tecnico', vista)
        self.assertIn('cotizador_nv_comision', vista)

    def test_factura_de_comision(self):
        """El concesionario carga el monto a facturar y ve su costo con IVA y la comisión, sin el desglose; la
        comisión nunca queda negativa (issue #46)."""
        externo = new_test_user(self.env, login='lider@conce-comision.com.ar', groups='sales_team.group_sale_salesman')
        with self.assertRaises(UserError):  # solo con el pedido confirmado
            self._cotizacion(user_id=externo.id).with_user(externo).write({'nv_monto_cliente': 1000})
        order = self._pedido(user_id=externo.id)
        self.plan.line_ids.with_context(default_sale_order_id=order.id).action_select_line()
        order.write({
            'nv_bonificacion_id': self.bonificacion.id,
            'nv_ajuste_ids': [Command.create({'name': 'Descuento por volumen', 'tipo': 'descuento', 'porcentaje': 10})],
        })
        costo = order.nv_total
        como_externo = order.with_user(externo)
        como_externo.write({'nv_monto_cliente': costo + 1000})
        self.assertAlmostEqual(como_externo.nv_costo_con_iva, costo)
        self.assertAlmostEqual(como_externo.nv_comision, 1000.0)
        order.invalidate_recordset()  # como en su propio pedido HTTP: sin lo que calculó el administrador
        self.assertEqual((como_externo.nv_total, como_externo.nv_importe_bonificacion), (0.0, 0.0))  # sin desglose
        self.assertAlmostEqual(como_externo.nv_costo_con_iva, costo)

        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            como_externo.write({'nv_monto_cliente': costo - 1})
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativo'):
            como_externo.write({'nv_monto_cliente': -1})
        como_externo.write({'nv_monto_cliente': costo})  # comisión cero: vale
        self.assertAlmostEqual(como_externo.nv_comision, 0.0)

        # Con el monto cargado, lo que sube el costo tampoco puede dejarla negativa
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            order.nv_bonificacion_id = False
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            order.nv_ajuste_ids.porcentaje = 5
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            order.nv_ajuste_ids.unlink()
        with self.assertRaisesRegex(ValidationError, 'no puede ser negativa'):
            order.action_nv_quitar_plan()  # el plan era un descuento
        # Sin monto cargado no se controla
        order.nv_monto_cliente = 0
        order.action_nv_quitar_plan()
        self.assertFalse(order.nv_comision)

    def test_anexo_tecnico_por_plantilla(self):
        """La máquina define la plantilla; el pedido confirmado la toma y se imprime con sus secciones."""
        plantilla = self.env['cotizador.anexo.plantilla'].create({'name': 'Sembradoras', 'anexo_definicion': [
            {'name': 'sec_maquina', 'string': 'Info SEMBRADORA', 'type': 'separator'},
            {'name': 'cuchillas', 'string': 'Cuchillas de corte', 'type': 'selection',
             'selection': [['lisa', 'Lisa'], ['turbo', 'Turbo Común']]},
            {'name': 'sec_tractor', 'string': 'Info TRACTOR', 'type': 'separator'},
            {'name': 'marca', 'string': 'Marca', 'type': 'char'},
        ]})
        self.config.modelo_id.cotizador_anexo_plantilla_id = plantilla
        order = self._cotizacion()
        self.assertFalse(order.cotizador_anexo_plantilla_id)
        order.action_confirm()
        self.assertEqual(order.cotizador_anexo_plantilla_id, plantilla)
        order.anexo_tecnico = {'cuchillas': 'turbo', 'marca': 'Marca de prueba'}
        self.assertEqual(order._cotizador_anexo_filas(), [
            {'seccion': True, 'label': 'Info SEMBRADORA', 'valor': ''},
            {'seccion': False, 'label': 'Cuchillas de corte', 'valor': 'Turbo Común'},
            {'seccion': True, 'label': 'Info TRACTOR', 'valor': ''},
            {'seccion': False, 'label': 'Marca', 'valor': 'Marca de prueba'},
        ])

        # Un pedido confirmado antes de que la máquina tuviera plantilla la toma con el botón
        self.config.modelo_id.cotizador_anexo_plantilla_id = False
        viejo = self._pedido()
        with self.assertRaises(UserError):
            viejo.action_nv_cargar_anexo()
        self.config.modelo_id.cotizador_anexo_plantilla_id = plantilla
        viejo.action_nv_cargar_anexo()
        self.assertEqual(viejo.cotizador_anexo_plantilla_id, plantilla)

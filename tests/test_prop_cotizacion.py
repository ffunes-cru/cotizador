"""@file
Propiedades de la cotización (issue #53, invariantes 7 a 12): secuencias al azar de cambios de líneas y ajustes.

Hypothesis arma una cotización y le aplica, en cualquier orden: máquinas configuradas, productos de otra alícuota
(21 % y exento, además del 10,5 % de las máquinas), cambios de cantidad y precio, borrado de líneas, descuentos y
recargos en porcentaje o monto fijo, plan de pago, equipo usado, *Actualizar precios* e *impuestos*, confirmar y
editar el pedido confirmado. Después de cada paso verifica:

- Inv. 7: cada ajuste en porcentaje tiene exactamente una línea por alícuota con neto de productos distinto de cero
  (y nunca se queda sin líneas).
- Inv. 8: en una cotización, el importe de cada ajuste en porcentaje es el del cálculo de referencia (_referencia()):
  por alícuota, en el orden de carga, cada uno sobre el neto que dejaron los anteriores, y el plan al final.
- Inv. 9: un ajuste de monto fijo no cambia con los productos, y al cargarlo su reparto suma exactamente el monto.
- Inv. 10: como máximo un plan de pago.
- Inv. 11: en un pedido confirmado, los ajustes solo cambian al elegir o quitar el plan.
- Inv. 12: la oportunidad tiene el cliente, el vendedor, el equipo y el concesionario de la cotización, y su
  ingreso esperado es el saldo (nunca negativo) del último pedido confirmado o, si no hay, de la última cotización.
"""
from collections import Counter

from odoo import Command, fields
from odoo.tests import new_test_user, tagged

from .common import MATRIX_CSV, CotizadorCase
from .propiedades import ajustes, informar, intentar, requiere_hypothesis, st

if st:
    from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, precondition, rule, \
        run_state_machine_as_test

    PORCENTAJE = st.one_of(st.integers(1, 30), st.floats(0.5, 30, allow_nan=False).map(lambda v: round(v, 2)))


def _es_ajuste(line):
    return not line.display_type and (line.is_descuento or line.is_recargo or line.is_plan_pago)


def _referencia(order):
    """Importe que corresponde a cada línea de ajuste en porcentaje, según la definición de la cascada.

    Por alícuota: neto de los productos; los ajustes (descuentos, recargos y montos fijos) en el orden en que se
    cargaron, cada uno sobre el neto que dejaron los anteriores; el plan de pago al final, sobre el neto con todos
    ellos. El equipo usado no forma parte de la base.

    @return dict {línea: importe esperado} de las líneas en porcentaje.
    """
    redondear = order.currency_id.round
    bases = {}
    for line in order.order_line.filtered(lambda l: not l.display_type and l._is_cotizador_product_line()):
        bases[line.tax_ids] = bases.get(line.tax_ids, 0.0) + line.price_subtotal
    esperado = {}
    for line in sorted(order.order_line.filtered(_es_ajuste), key=lambda l: (l.is_plan_pago, l.id)):
        base = bases.get(line.tax_ids, 0.0)
        if line.cotizador_pct:
            signo = -1 if line.is_descuento else 1
            esperado[line] = redondear(base * signo * line.cotizador_pct / 100)
        bases[line.tax_ids] = base + line.price_unit * line.product_uom_qty
    return esperado


def _maquina_de_estados(caso, estadisticas):
    """@param caso Instancia de TestPropiedadesCotizacion.
    @param estadisticas Counter de operaciones hechas y rechazadas.
    @return Clase RuleBasedStateMachine."""
    env = caso.env
    personal = caso.personal
    alicuotas = {'10,5': caso.iva105, '21': caso.iva21, 'exento': env['account.tax']}

    class Cotizacion(RuleBasedStateMachine):

        def __init__(self):
            super().__init__()
            self.punto = env.cr.savepoint()
            self.fijos = {}  # id de línea de monto fijo → precio al cargarla
            self.ajustes_confirmados = None  # {id de línea: precio} al confirmar o cambiar el plan confirmado

        def teardown(self):
            self.punto.close(rollback=True)
            env.invalidate_all()

        @property
        def order(self):
            return self._order.with_user(personal)

        def _hacer(self, nombre, operacion):
            hecha, resultado = intentar(env, estadisticas, nombre, operacion)
            return hecha

        def _foto_de_ajustes(self):
            return {line.id: line.price_unit for line in self.order.order_line.filtered(_es_ajuste)}

        def _productos(self):
            return self.order.order_line.filtered(lambda l: not l.display_type and l._is_cotizador_product_line())

        @initialize()
        def cotizacion_con_una_maquina(self):
            order = caso._order(user_id=personal.id).with_user(personal)
            env['cotizador.configurator.service'].with_user(personal).confirm_configuration(
                order.id, caso.config.id, caso.config._get_default_accessory_lines().ids)
            self._order = order

        def es_cotizacion(self):
            return self.order.state in ('draft', 'sent')

        # --- Líneas ---

        @precondition(es_cotizacion)
        @rule(grande=st.booleans())
        def agregar_maquina(self, grande):
            config = caso.config_18 if grande else caso.config
            self._hacer('agregar máquina', lambda: env['cotizador.configurator.service'].with_user(personal)
                        .confirm_configuration(self.order.id, config.id, config._get_default_accessory_lines().ids))

        @precondition(es_cotizacion)
        @rule(alicuota=st.sampled_from(['21', '21', 'exento', '10,5']), precio=st.integers(1, 800),
              cantidad=st.integers(1, 4))
        def agregar_producto(self, alicuota, precio, cantidad):
            self._hacer('agregar producto', lambda: self.order.write({'order_line': [Command.create({
                'product_id': caso.repuesto.id, 'product_uom_qty': cantidad, 'price_unit': precio,
                'tax_ids': [Command.set(alicuotas[alicuota].ids)]})]}))

        @rule(indice=st.integers(0, 20), precio=st.integers(0, 3000), cantidad=st.integers(1, 5),
              que=st.sampled_from(['precio', 'cantidad', 'alícuota']), alicuota=st.sampled_from(['21', 'exento', '10,5']))
        def cambiar_linea(self, indice, precio, cantidad, que, alicuota):
            productos = self._productos()
            if not productos:
                return
            line = productos[indice % len(productos)]
            vals = {'precio': {'price_unit': precio}, 'cantidad': {'product_uom_qty': cantidad},
                    'alícuota': {'tax_ids': [Command.set(alicuotas[alicuota].ids)]}}[que]
            hecha = self._hacer(f'cambiar {que}', lambda: line.write(vals))
            if hecha and self.order.state == 'sale':
                estadisticas['editar pedido confirmado: hecha'] += 1

        @precondition(es_cotizacion)
        @rule(indice=st.integers(0, 20))
        def borrar_producto(self, indice):
            productos = self._productos().filtered(lambda l: l.product_id == caso.repuesto)
            if productos:
                line = productos[indice % len(productos)]
                self._hacer('borrar producto', lambda: line.unlink())

        # --- Ajustes ---

        @precondition(es_cotizacion)
        @rule(recargo=st.booleans(), porcentual=st.booleans(), porcentaje=PORCENTAJE, monto=st.integers(1, 2000))
        def agregar_ajuste(self, recargo, porcentual, porcentaje, monto):
            antes = set(self.order.order_line.ids)
            asistente = env['cotizador.descuento.wizard'].with_user(personal).create({
                'sale_order_id': self.order.id, 'tipo_ajuste': 'recargo' if recargo else 'descuento',
                'tipo_calculo': 'porcentaje' if porcentual else 'monto', 'porcentaje': porcentaje,
                'monto_fijo': monto, 'nombre': 'Ajuste'})
            if not self._hacer('agregar ajuste', asistente.action_confirm):
                return
            nuevas = self.order.order_line.filtered(lambda l: l.id not in antes and _es_ajuste(l))
            if not porcentual:
                # Inv. 9: el reparto entre alícuotas suma exactamente el monto
                total = sum(nuevas.mapped('price_unit'))
                assert self.order.currency_id.is_zero(abs(total) - monto), f'el reparto de {monto} suma {total}'
                self.fijos.update({line.id: line.price_unit for line in nuevas})

        @precondition(es_cotizacion)
        @rule(indice=st.integers(0, 20))
        def borrar_ajuste(self, indice):
            ajustes_ = self.order.order_line.filtered(lambda l: _es_ajuste(l) and not l.is_plan_pago)
            if ajustes_:
                numero = ajustes_[indice % len(ajustes_)].cotizador_ajuste
                lineas = ajustes_.filtered(lambda l: l.cotizador_ajuste == numero)
                self._hacer('borrar ajuste', lambda: lineas.unlink())

        @rule(opcion=st.integers(0, 2))
        def elegir_o_quitar_plan(self, opcion):
            order = self.order
            if order.order_line.filtered('is_plan_pago'):
                if order.state == 'sale':
                    hecha = self._hacer('quitar plan', order.action_nv_quitar_plan)
                else:
                    hecha = self._hacer('quitar plan', lambda: order.order_line.filtered('is_plan_pago').unlink())
            else:
                linea = caso.plan.line_ids[opcion]
                hecha = self._hacer('elegir plan', lambda: linea.with_user(personal).with_context(
                    default_sale_order_id=order.id).action_select_line())
            if hecha and order.state == 'sale':
                self.ajustes_confirmados = self._foto_de_ajustes()

        @precondition(es_cotizacion)
        @rule(monto=st.integers(1, 3000))
        def agregar_usado(self, monto):
            asistente = env['equipo.usado.wizard'].with_user(personal).create(
                {'sale_order_id': self.order.id, 'descripcion': 'Usado', 'monto': monto})
            self._hacer('agregar usado', asistente.action_confirm)

        @precondition(es_cotizacion)
        @rule(que=st.sampled_from(['precios', 'impuestos']))
        def actualizar(self, que):
            accion = self.order.action_update_prices if que == 'precios' else self.order.action_update_taxes
            self._hacer(f'actualizar {que}', accion)

        @precondition(es_cotizacion)
        @rule()
        def confirmar(self):
            if self._hacer('confirmar', self.order.action_confirm):
                self.ajustes_confirmados = self._foto_de_ajustes()

        # --- Invariantes ---

        @invariant()
        def una_linea_por_alicuota(self):
            """Inv. 7."""
            if not hasattr(self, '_order'):
                return
            order = self.order
            if order.state != 'sale':
                grupos = {line.tax_ids for line in self._productos() if True}
                con_neto = {taxes for taxes in grupos if not order.currency_id.is_zero(sum(
                    self._productos().filtered(lambda l: l.tax_ids == taxes).mapped('price_subtotal')))}
                porcentuales = order.order_line.filtered(lambda l: _es_ajuste(l) and l.cotizador_pct)
                for numero in set(porcentuales.mapped('cotizador_ajuste')):
                    lineas = porcentuales.filtered(lambda l: l.cotizador_ajuste == numero)
                    alicuotas_ = [line.tax_ids for line in lineas]
                    assert len(alicuotas_) == len(set(alicuotas_)), f'ajuste {numero} con dos líneas de una alícuota'
                    if con_neto:
                        assert set(alicuotas_) == con_neto, \
                            f'ajuste {numero} en {[t.mapped("name") for t in alicuotas_]}, productos en ' \
                            f'{[t.mapped("name") for t in con_neto]}'

        @invariant()
        def importes_en_cascada(self):
            """Inv. 8."""
            if hasattr(self, '_order') and self.es_cotizacion():
                for line, importe in _referencia(self.order).items():
                    assert self.order.currency_id.is_zero(line.price_unit - importe), \
                        f'{line.name}: {line.price_unit}, la cascada da {importe}'

        @invariant()
        def montos_fijos_quietos(self):
            """Inv. 9."""
            if not hasattr(self, '_order'):
                return
            for line in env['sale.order.line'].browse(list(self.fijos)).exists():
                assert self.order.currency_id.is_zero(line.price_unit - self.fijos[line.id]), \
                    f'el monto fijo {line.name} pasó de {self.fijos[line.id]} a {line.price_unit}'

        @invariant()
        def un_solo_plan(self):
            """Inv. 10."""
            if hasattr(self, '_order'):
                planes = self.order.order_line.filtered(lambda l: l.is_plan_pago and not l.display_type)
                assert len(set(planes.mapped('cotizador_ajuste'))) <= 1, 'más de un plan de pago'

        @invariant()
        def confirmado_quieto(self):
            """Inv. 11."""
            if hasattr(self, '_order') and self.order.state == 'sale' and self.ajustes_confirmados is not None:
                assert self._foto_de_ajustes() == self.ajustes_confirmados, \
                    'un ajuste del pedido confirmado cambió sin cambiar el plan'

        @invariant()
        def oportunidad_al_dia(self):
            """Inv. 12."""
            if not hasattr(self, '_order'):
                return
            order = self._order
            lead = order.opportunity_id
            if not lead:
                return
            estadisticas['oportunidad controlada'] += 1
            assert (lead.partner_id, lead.user_id, lead.team_id) == (order.partner_id, order.user_id, order.team_id)
            assert lead.concesionario_id == order.concesionario_id
            pedidos = lead.order_ids.filtered(lambda o: o.state != 'cancel')
            confirmados = pedidos.filtered(lambda o: o.state in ('sale', 'done'))
            fecha = lambda o: o.date_order or o.create_date or fields.Datetime.now()  # noqa: E731
            ultimo = max(confirmados or pedidos, key=fecha)
            esperado = ultimo.currency_id._convert(max(ultimo.amount_total, 0.0), lead.company_currency,
                                                   ultimo.company_id, ultimo.date_order or fields.Date.today())
            assert lead.company_currency.is_zero(lead.expected_revenue - esperado), \
                f'ingreso esperado {lead.expected_revenue}, el saldo da {esperado}'
            assert lead.expected_revenue >= 0

    return Cotizacion


@tagged('post_install', '-at_install')
@requiere_hypothesis
class TestPropiedadesCotizacion(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._import(MATRIX_CSV)
        cls.config = cls._config('Pionera', '16 Lineas', '52 cm')
        cls.config_18 = cls._config('Pionera', '18 Lineas', '52 cm')
        Tax = cls.env['account.tax']
        cls.iva105 = Tax.create({'name': 'IVA 10,5', 'amount': 10.5, 'type_tax_use': 'sale'})
        cls.iva21 = Tax.create({'name': 'IVA 21', 'amount': 21, 'type_tax_use': 'sale'})
        cls.env.company.cotizador_tax_id = cls.iva105
        cls.repuesto = cls.env['product.product'].create({'name': 'Repuesto', 'list_price': 100})
        cls.plan = cls.env['cotizador.plan.pago.template'].create({
            'name': 'Cheques', 'tipo': 'cheques',
            'line_ids': [Command.create({'plan_cheques': plan, 'descuento': pct})
                         for plan, pct in (('30-60-90', -5), ('Contado', -12.5), ('180', 3.5))],
        })
        cls.personal = new_test_user(cls.env, login='cotiza@crucianelli.com',
                                     groups='sales_team.group_sale_salesman_all_leads')

    def test_cotizacion_en_secuencias_al_azar(self):
        self.assertIsNotNone(st, 'COTIZADOR_EXIGIR_HYPOTHESIS está activo y Hypothesis no está instalado')
        estadisticas = Counter()
        run_state_machine_as_test(_maquina_de_estados(self, estadisticas), settings=ajustes(150, pasos=50))
        informar('Cotización', estadisticas)
        for operacion in ('agregar máquina', 'agregar producto', 'cambiar precio', 'cambiar cantidad',
                          'cambiar alícuota', 'borrar producto', 'agregar ajuste', 'borrar ajuste', 'elegir plan',
                          'quitar plan', 'agregar usado', 'actualizar precios', 'actualizar impuestos', 'confirmar',
                          'editar pedido confirmado'):
            self.assertTrue(estadisticas[f'{operacion}: hecha'], f'nunca se hizo: {operacion}')
        self.assertTrue(estadisticas['agregar ajuste: rechazada'], 'nunca se rechazó un ajuste (p. ej. mayor al neto)')
        self.assertGreater(estadisticas['oportunidad controlada'], 100)

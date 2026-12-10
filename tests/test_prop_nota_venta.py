"""@file
Propiedades de la Nota de Venta (issue #53, invariantes 3 a 6): secuencias al azar sobre un pedido confirmado.

Cada operación la intenta un usuario elegido por su rol: casi siempre el que corresponde (el personal de Crucianelli
para la bonificación, los ajustes y el plan; el concesionario para el monto a facturar) y a veces el otro. Después
de cada paso se verifica:

- Inv. 3: los importes son los del cálculo de referencia de este archivo (_referencia()), escrito a partir de la
  definición del issue #45 y no del código del módulo.
- Inv. 4: reordenar los ajustes de monto fijo entre sí no cambia nada.
- Inv. 5: con el monto a facturar cargado, la comisión nunca es negativa.
- Inv. 6: el concesionario no ve el desglose: ve su costo con IVA y la comisión, y nada de bonificaciones ni ajustes.

Además prueba los caminos que no son de la pestaña: crear un pedido con datos de la Nota de Venta, cambiar el
porcentaje de una bonificación y volver a confirmar un pedido con otros precios.
"""
from collections import Counter

from odoo import Command
from odoo.tests import new_test_user, tagged

from .common import MATRIX_CSV, CotizadorCase
from .propiedades import ajustes, informar, intentar, requiere_hypothesis, st

if st:
    from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, rule, run_state_machine_as_test

    ## Quién intenta una operación del personal o del concesionario; el primero es el habitual.
    ROL_PERSONAL = st.sampled_from(['personal', 'personal', 'personal', 'concesionario'])
    ROL_CONCESIONARIO = st.sampled_from(['concesionario', 'concesionario', 'concesionario', 'personal'])
    PORCENTAJE = st.one_of(st.integers(0, 30), st.floats(0, 30, allow_nan=False).map(lambda v: round(v, 2)))


def _referencia(order):
    """Cálculo de la Nota de Venta según su definición (issue #45), sin usar el código del módulo.

    Precio de lista → descuentos y recargos en porcentaje, en el orden de la lista, cada uno sobre el resultado del
    anterior → los de monto fijo → recargo o descuento del plan → bonificación = Sub Total Costo Concesionario →
    IVA en la misma proporción que el precio de lista → total. Cada importe se redondea a la moneda.

    @param order Pedido, leído como el personal de Crucianelli.
    @return dict con los importes de cada campo.
    """
    redondear = order.currency_id.round
    productos = order.order_line.filtered(lambda l: not l.display_type and l._is_cotizador_product_line())
    lista = sum(productos.mapped('price_subtotal'))
    iva_lista = sum(productos.mapped('price_tax'))
    ordenados = sorted(order.nv_ajuste_ids, key=lambda a: (a.sequence, a.id))
    monto, ajustes_total = lista, 0.0
    for ajuste in [a for a in ordenados if a.tipo_calculo == 'porcentaje'] + \
                  [a for a in ordenados if a.tipo_calculo != 'porcentaje']:
        valor = abs(redondear(monto * ajuste.porcentaje / 100 if ajuste.tipo_calculo == 'porcentaje' else ajuste.monto))
        valor = -valor if ajuste.tipo == 'descuento' else valor
        monto += valor
        ajustes_total += valor
    plan_linea = order.order_line.filtered(lambda l: l.is_plan_pago and not l.display_type)[:1]
    plan = redondear(monto * plan_linea.cotizador_pct / 100)
    monto += plan
    bonificacion = -redondear(monto * order.nv_bonificacion_id.porcentaje / 100)
    neto = monto + bonificacion
    iva = redondear(iva_lista * neto / lista) if lista else 0.0
    return {'nv_precio_lista': lista, 'nv_importe_ajustes': ajustes_total, 'nv_importe_plan': plan,
            'nv_importe_bonificacion': bonificacion, 'nv_neto': neto, 'nv_iva': iva, 'nv_total': neto + iva}


def _maquina_de_estados(caso, estadisticas):
    """@param caso Instancia de TestPropiedadesNotaVenta.
    @param estadisticas Counter de operaciones hechas y rechazadas.
    @return Clase RuleBasedStateMachine."""
    env = caso.env
    usuarios = {'personal': caso.personal, 'concesionario': caso.concesionario}

    class NotaVenta(RuleBasedStateMachine):

        def __init__(self):
            super().__init__()
            self.punto = env.cr.savepoint()

        def teardown(self):
            self.punto.close(rollback=True)
            env.invalidate_all()

        def _como(self, rol, registros=None):
            registros = self.order if registros is None else registros
            return registros.with_user(usuarios[rol])

        def _hacer(self, nombre, rol, operacion, solo_personal=False):
            """Intenta la operación; si es del personal y la hizo el concesionario, falla la prueba."""
            hecha, _ = intentar(env, estadisticas, nombre, operacion)
            assert not (hecha and solo_personal and rol == 'concesionario'), \
                f'el concesionario pudo {nombre}'
            return hecha

        @initialize()
        def pedido_confirmado(self):
            order = caso._order(user_id=caso.concesionario.id)
            env['cotizador.configurator.service'].confirm_configuration(
                order.id, caso.config.id, caso.config._get_default_accessory_lines().ids)
            order.action_confirm()
            self.order = order

        # --- Operaciones del personal de Crucianelli ---

        @rule(indice=st.integers(0, 3), rol=ROL_PERSONAL)
        def elegir_bonificacion(self, indice, rol):
            bonificacion = caso.bonificaciones[indice] if indice < len(caso.bonificaciones) else False
            self._hacer('elegir bonificación', rol, lambda: self._como(rol).write(
                {'nv_bonificacion_id': bonificacion.id if bonificacion else False}), solo_personal=True)

        @rule(tipo=st.sampled_from(['descuento', 'recargo']), porcentual=st.booleans(), porcentaje=PORCENTAJE,
              monto=st.integers(0, 300), secuencia=st.integers(0, 5), rol=ROL_PERSONAL)
        def agregar_ajuste(self, tipo, porcentual, porcentaje, monto, secuencia, rol):
            vals = {'name': 'Ajuste', 'tipo': tipo, 'tipo_calculo': 'porcentaje' if porcentual else 'monto',
                    'porcentaje': porcentaje, 'monto': monto, 'sequence': secuencia}
            self._hacer('agregar ajuste', rol, lambda: self._como(rol).write(
                {'nv_ajuste_ids': [Command.create(vals)]}), solo_personal=True)

        @rule(indice=st.integers(0, 5), porcentaje=PORCENTAJE, monto=st.integers(0, 300),
              secuencia=st.integers(0, 5), rol=ROL_PERSONAL)
        def editar_ajuste(self, indice, porcentaje, monto, secuencia, rol):
            if self.order.nv_ajuste_ids:
                ajuste = self.order.nv_ajuste_ids[indice % len(self.order.nv_ajuste_ids)]
                self._hacer('editar ajuste', rol, lambda: self._como(rol, ajuste).write(
                    {'porcentaje': porcentaje, 'monto': monto, 'sequence': secuencia}), solo_personal=True)

        @rule(indice=st.integers(0, 5), rol=ROL_PERSONAL)
        def borrar_ajuste(self, indice, rol):
            if self.order.nv_ajuste_ids:
                ajuste = self.order.nv_ajuste_ids[indice % len(self.order.nv_ajuste_ids)]
                self._hacer('borrar ajuste', rol, lambda: self._como(rol, ajuste).unlink(), solo_personal=True)

        @rule(opcion=st.integers(0, 3))
        def elegir_o_quitar_plan(self, opcion):
            if self.order.nv_plan:
                self._hacer('quitar plan', 'personal', lambda: self._como('personal').action_nv_quitar_plan())
            elif opcion < len(caso.plan.line_ids):
                linea = caso.plan.line_ids[opcion]
                self._hacer('elegir plan', 'personal', lambda: linea.with_user(caso.personal).with_context(
                    default_sale_order_id=self.order.id).action_select_line())

        @rule()
        def reordenar_montos_fijos(self):
            """Inv. 4: invertir el orden de los montos fijos no cambia ningún importe."""
            fijos = self.order.nv_ajuste_ids.filtered(lambda a: a.tipo_calculo == 'monto')
            if len(fijos) < 2:
                return
            antes = {campo: self.order[campo] for campo in _referencia(self.order)}
            secuencias = fijos.mapped('sequence')
            for ajuste, secuencia in zip(fijos, reversed(secuencias)):
                ajuste.sequence = secuencia
            env.invalidate_all()
            despues = {campo: self.order[campo] for campo in antes}
            assert antes == despues, f'reordenar los montos fijos cambió los importes: {antes} → {despues}'
            estadisticas['reordenar montos fijos: hecha'] += 1

        @rule(indice=st.integers(0, 2), porcentaje=PORCENTAJE)
        def cambiar_porcentaje_de_bonificacion(self, indice, porcentaje):
            bonificacion = caso.bonificaciones[indice]
            self._hacer('cambiar % de bonificación', 'personal', lambda: bonificacion.write({'porcentaje': porcentaje}))

        @rule(factor=st.sampled_from([0.8, 0.95, 1.0, 1.1, 1.3]))
        def reconfirmar_con_otro_precio(self, factor):
            """Cancelar, volver a cotización, cambiar el precio de la máquina y confirmar de nuevo."""
            def operacion():
                order = self._como('personal')
                order.with_context(disable_cancel_warning=True).action_cancel()
                order.action_draft()
                maquina = order.order_line.filtered(lambda l: l.product_id.product_tmpl_id == caso.config.modelo_id)
                maquina.price_unit = order.currency_id.round(maquina.price_unit * factor)
                order.action_confirm()
            self._hacer('reconfirmar con otro precio', 'personal', operacion)

        # --- Operaciones del concesionario ---

        @rule(factor=st.sampled_from([0, 0.5, 0.95, 1.0, 1.0, 1.05, 1.5]), rol=ROL_CONCESIONARIO)
        def cargar_monto_a_facturar(self, factor, rol):
            costo = self.order.nv_costo_con_iva
            monto = self.order.currency_id.round(costo * factor)
            if factor == 1.0 and costo:
                monto = costo  # comisión cero: el borde
            self._hacer('cargar monto a facturar', rol, lambda: self._como(rol).write({'nv_monto_cliente': monto}))

        @rule(con_bonificacion=st.booleans(), con_monto=st.booleans(), rol=ROL_CONCESIONARIO)
        def crear_pedido_con_nota_de_venta(self, con_bonificacion, con_monto, rol):
            """Nadie crea un pedido con datos de la Nota de Venta: se cargan recién con el pedido confirmado."""
            vals = {'partner_id': caso.cliente_concesionario.id, 'pricelist_id': caso.pricelist.id,
                    'user_id': caso.concesionario.id}
            if con_bonificacion:
                vals['nv_bonificacion_id'] = caso.bonificaciones[0].id
            if con_monto:
                vals['nv_monto_cliente'] = 1000
            nombre = 'crear pedido con Nota de Venta' if con_bonificacion or con_monto else 'crear pedido'
            hecha = self._hacer(nombre, rol, lambda: self._como(rol, env['sale.order']).create(vals))
            assert not hecha or not (con_bonificacion or con_monto), \
                f'{rol} creó un pedido con datos de la Nota de Venta'

        # --- Invariantes ---

        @invariant()
        def importes_de_referencia(self):
            """Inv. 3."""
            if not hasattr(self, 'order'):
                return
            env.invalidate_all()
            order = self._como('personal')
            if order.state != 'sale':
                return
            esperado = _referencia(order)
            for campo, valor in esperado.items():
                assert order.currency_id.is_zero(order[campo] - valor), \
                    f'{campo}: {order[campo]} y la referencia da {valor}'
            assert order.currency_id.is_zero(order.nv_costo_con_iva - esperado['nv_total'])

        @invariant()
        def comision_nunca_negativa(self):
            """Inv. 5."""
            if hasattr(self, 'order') and self.order.state == 'sale' and self.order.nv_monto_cliente:
                assert self.order.currency_id.compare_amounts(self.order.nv_comision, 0) >= 0, \
                    f'comisión negativa: {self.order.nv_comision}'
                estadisticas['comisión con monto cargado'] += 1

        @invariant()
        def el_concesionario_no_ve_el_desglose(self):
            """Inv. 6."""
            if not hasattr(self, 'order'):
                return
            env.invalidate_all()  # como en su propio pedido HTTP
            suyo = self._como('concesionario')
            for campo in ('nv_precio_lista', 'nv_importe_ajustes', 'nv_importe_plan', 'nv_importe_bonificacion',
                          'nv_neto', 'nv_iva', 'nv_total'):
                assert suyo[campo] == 0, f'el concesionario ve {campo} = {suyo[campo]}'
            assert not suyo.nv_bonificacion_pct_texto
            assert not self._como('concesionario', env['cotizador.bonificacion']).search([])
            assert not self._como('concesionario', env['cotizador.nv.ajuste']).search([('order_id', '=', suyo.id)])
            env.invalidate_all()
            personal = self._como('personal')
            if personal.state == 'sale':
                assert suyo.nv_costo_con_iva == personal.nv_total, 'el concesionario no ve su costo con IVA'
            env.invalidate_all()

    return NotaVenta


@tagged('post_install', '-at_install')
@requiere_hypothesis
class TestPropiedadesNotaVenta(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        """Matriz de ejemplo, IVA 10,5 %, tres bonificaciones y un plan con descuento, sin recargo y con recargo."""
        super().setUpClass()
        cls._import(MATRIX_CSV)
        cls.config = cls._config('Pionera', '16 Lineas', '52 cm')
        cls.env.company.cotizador_tax_id = cls.env['account.tax'].create(
            {'name': 'IVA 10,5', 'amount': 10.5, 'type_tax_use': 'sale'})
        cls.bonificaciones = cls.env['cotizador.bonificacion'].create([
            {'name': f'Bonificación {pct}', 'porcentaje': pct} for pct in (5, 12.5, 0)])
        cls.plan = cls.env['cotizador.plan.pago.template'].create({
            'name': 'Cheques', 'tipo': 'cheques',
            'line_ids': [Command.create({'plan_cheques': plan, 'descuento': pct})
                         for plan, pct in (('30-60-90', -5), ('Contado', 0), ('180', 3.5))],
        })
        cls.personal = new_test_user(cls.env, login='ventas@crucianelli.com',
                                     groups='sales_team.group_sale_salesman_all_leads')
        cls.concesionario = new_test_user(cls.env, login='vendedor@conce-prop.com.ar',
                                          groups='sales_team.group_sale_salesman')
        cls.env['crm.team'].create({'name': 'Concesionario Prop', 'member_ids': [Command.set(cls.concesionario.ids)]})
        # Un cliente que el concesionario ve: el pedido que crea se rechaza por la Nota de Venta, no por el cliente
        cls.cliente_concesionario = cls.env['res.partner'].with_user(cls.concesionario).create({'name': 'Cliente Conc'})

    def test_nota_de_venta_en_secuencias_al_azar(self):
        self.assertIsNotNone(st, 'COTIZADOR_EXIGIR_HYPOTHESIS está activo y Hypothesis no está instalado')
        self.assertTrue(self.concesionario._cotizador_es_externo())
        estadisticas = Counter()
        run_state_machine_as_test(_maquina_de_estados(self, estadisticas), settings=ajustes(150, pasos=40))
        informar('Nota de Venta', estadisticas)
        # Que la exploración no haya sido vacía
        for operacion in ('elegir bonificación', 'agregar ajuste', 'editar ajuste', 'borrar ajuste', 'elegir plan',
                          'quitar plan', 'cargar monto a facturar', 'reconfirmar con otro precio',
                          'cambiar % de bonificación'):
            self.assertTrue(estadisticas[f'{operacion}: hecha'], f'nunca se hizo: {operacion}')
        self.assertTrue(estadisticas['crear pedido: hecha'], 'nunca se creó un pedido: el rechazo no prueba nada')
        for operacion in ('cargar monto a facturar', 'elegir bonificación', 'crear pedido con Nota de Venta'):
            self.assertTrue(estadisticas[f'{operacion}: rechazada'], f'nunca se rechazó: {operacion}')
        self.assertTrue(estadisticas['reordenar montos fijos: hecha'])
        self.assertGreater(estadisticas['comisión con monto cargado'], 100)

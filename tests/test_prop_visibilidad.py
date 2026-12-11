"""@file
Propiedades de visibilidad por roles (issue #53, invariantes 13 a 15): secuencias al azar de operaciones de dos
concesionarios, un supervisor de zona y el personal de Crucianelli.

Cada operación la intenta cualquiera de los usuarios, sobre contactos, cotizaciones y oportunidades de cualquiera:
crear clientes y contactos, cotizar, poner direcciones de facturación y entrega, cambiar equipo y vendedor, enlazar
oportunidades, colgar un contacto de una empresa y compartir clientes. Lo que no le corresponde se tiene que
rechazar; y aunque se haga, nunca puede romper:

- Inv. 13: un externo ve exactamente sus cotizaciones (el vendedor) o las de su equipo (el líder); todo contacto que
  aparece en una cotización u oportunidad que ve también lo puede ver, y solo cuelga contactos de empresas que ve.
  Lo que hace un concesionario no le hace ver nada nuevo al otro.
- Inv. 14: el supervisor ve exactamente su zona y lo suyo, y lo que hace no cambia nada de lo que solo puede leer.
- Inv. 15: la cotización de un vendedor externo queda en un equipo de su concesionario, y su concesionario es la
  empresa de ese equipo.
"""
from collections import Counter
from itertools import count

from odoo import Command
from odoo.tests import new_test_user, tagged

from .common import CotizadorCase
from .propiedades import ajustes, informar, intentar, requiere_hypothesis, st

if st:
    from hypothesis.stateful import Bundle, RuleBasedStateMachine, initialize, invariant, multiple, rule, \
        run_state_machine_as_test

    ACTOR = st.sampled_from(['vA', 'lA', 'vB', 'lB', 'sup', 'staff'])
    EXTERNOS = ('vA', 'lA', 'vB', 'lB')
    ## Colgar un contacto de otra empresa lo prueban los concesionarios: que el personal cambie la empresa de un
    ## contacto ajusta con quién se comparte solo hacia adelante (observación del issue #53).
    ACTOR_EXTERNO = st.sampled_from(EXTERNOS)

## Concesionario de cada usuario externo.
CONCESIONARIO = {'vA': 'A', 'lA': 'A', 'vB': 'B', 'lB': 'B'}


def _maquina_de_estados(caso, estadisticas):
    """@param caso Instancia de TestPropiedadesVisibilidad.
    @param estadisticas Counter de operaciones hechas y rechazadas.
    @return Clase RuleBasedStateMachine."""
    env = caso.env
    usuarios = caso.usuarios
    equipos = {'A': caso.equipo_a, 'B': caso.equipo_b, 'interno': caso.equipo_interno}
    numero = count(1)
    Partner, Order, Lead = env['res.partner'], env['sale.order'], env['crm.lead']

    def ve(actor, registros):
        """@return Los registros de `registros` que el usuario encuentra."""
        return registros.with_user(usuarios[actor]).search([('id', 'in', registros.ids)])

    class Visibilidad(RuleBasedStateMachine):
        contactos = Bundle('contactos')
        cotizaciones = Bundle('cotizaciones')
        oportunidades = Bundle('oportunidades')

        def __init__(self):
            super().__init__()
            self.punto = env.cr.savepoint()

        def teardown(self):
            self.punto.close(rollback=True)
            env.invalidate_all()

        def _todos(self):
            return (Partner.search([('id', 'in', caso.contactos_base.ids)]) | Partner.search([('ref', '=like', 'PROP-%')]),
                    Order.search([('client_order_ref', '=like', 'PROP-%')]),
                    Lead.search([('name', '=like', 'PROP-%')]))

        def _hacer(self, actor, nombre, operacion, cotizacion=None):
            """Intenta la operación como `actor` y controla lo que no puede cambiar nunca, se haga o no.

            @param cotizacion La cotización que toca la operación, si toca una.
            """
            contactos, cotizaciones, oportunidades = self._todos()
            # Lo que ve cada externo del otro concesionario (un externo no le muestra nada nuevo al otro)
            otros = [u for u in EXTERNOS if actor in EXTERNOS and CONCESIONARIO[u] != CONCESIONARIO[actor]]
            antes = {u: (set(ve(u, contactos).ids), set(ve(u, cotizaciones).ids), set(ve(u, oportunidades).ids))
                     for u in otros}
            # Lo que el supervisor solo puede leer
            ajenos = list(cotizaciones) + list(oportunidades) if actor == 'sup' else []
            foto = {r: (r.partner_id, r.user_id, r.team_id) for r in ajenos
                    if not self._puede_escribir('sup', r)}
            hecha, resultado = intentar(env, estadisticas, nombre, operacion)
            contactos, cotizaciones, oportunidades = self._todos()
            for u, (c, q, o) in antes.items():
                # Un contacto nuevo de una empresa que el otro ya veía lo ve por diseño: los contactos heredan los
                # concesionarios de su empresa
                nuevos = ve(u, contactos).filtered(lambda p: p.id not in c and p.commercial_partner_id.id not in c)
                assert not nuevos, f'{actor} ({nombre}) le mostró contactos a {u}: {nuevos.mapped("name")}'
                assert set(ve(u, cotizaciones).ids) <= q, f'{actor} ({nombre}) le mostró cotizaciones a {u}'
                assert set(ve(u, oportunidades).ids) <= o, f'{actor} ({nombre}) le mostró oportunidades a {u}'
            order = (resultado if nombre == 'cotizar' else cotizacion)
            if hecha and actor in EXTERNOS and order:
                order = order.with_env(env)
                # Inv. 15: un externo no deja una cotización en un equipo ni con un vendedor de otro concesionario
                # Solo lo que cambió la operación: el personal puede dejar una cotización de su vendedor en el equipo
                # de un concesionario, y que el líder la toque no es pasársela a nadie
                equipos = usuarios[actor]._cotizador_concesionarios()
                if nombre in ('cotizar', 'cambiar equipo'):
                    assert order.team_id <= equipos, \
                        f'{actor} ({nombre}) dejó la cotización en el equipo {order.team_id.name}'
                if nombre in ('cotizar', 'cambiar vendedor'):
                    assert order.user_id <= usuarios[actor] | equipos.member_ids | equipos.user_id, \
                        f'{actor} ({nombre}) le pasó la cotización a {order.user_id.login}'
            for r, valores in foto.items():
                assert (r.partner_id, r.user_id, r.team_id) == valores, \
                    f'el supervisor ({nombre}) cambió {r._name} {r.id}, que solo puede leer'
            return hecha, resultado

        def _puede_escribir(self, actor, registro):
            try:
                registro.with_user(usuarios[actor]).check_access('write')
            except Exception:  # noqa: BLE001 - AccessError: no puede
                return False
            return True

        @initialize(target=contactos)
        def clientes_iniciales(self):
            return multiple(*caso.contactos_base)

        # --- Contactos ---

        @rule(target=contactos, actor=ACTOR, empresa=st.booleans())
        def crear_cliente(self, actor, empresa):
            vals = {'name': f'Cliente {next(numero)}', 'ref': f'PROP-{next(numero)}', 'is_company': empresa}
            hecha, partner = self._hacer(actor, 'crear cliente', lambda: Partner.with_user(usuarios[actor]).create(vals))
            return partner.with_env(env) if hecha else multiple()

        def _padre_visible(self, actor, padre, hecha, nombre):
            """Inv. 13: un externo solo cuelga contactos de empresas que ve (si no, el contacto le mostraba el nombre
            y el CUIT de la empresa)."""
            if hecha and actor in EXTERNOS:
                assert padre in self._visto, f'{actor} ({nombre}) colgó un contacto de una empresa que no ve'

        @rule(target=contactos, actor=ACTOR, padre=contactos)
        def crear_contacto(self, actor, padre):
            self._visto = ve(actor, padre)
            vals = {'name': f'Contacto {next(numero)}', 'ref': f'PROP-{next(numero)}', 'parent_id': padre.id}
            hecha, partner = self._hacer(actor, 'crear contacto', lambda: Partner.with_user(usuarios[actor]).create(vals))
            self._padre_visible(actor, padre, hecha, 'crear contacto')
            return partner.with_env(env) if hecha else multiple()

        @rule(actor=ACTOR_EXTERNO, contacto=contactos, padre=contactos)
        def colgar_contacto(self, actor, contacto, padre):
            if contacto != padre and not contacto.is_company and padre not in contacto.child_ids:
                self._visto = ve(actor, padre)
                hecha, _ = self._hacer(actor, 'colgar contacto', lambda: contacto.with_user(usuarios[actor]).write(
                    {'parent_id': padre.id, 'type': 'other'}))
                self._padre_visible(actor, padre, hecha, 'colgar contacto')

        @rule(contacto=contactos, equipo=st.sampled_from(['A', 'B']))
        def compartir_cliente(self, contacto, equipo):
            self._hacer('staff', 'compartir cliente', lambda: contacto.with_user(usuarios['staff']).write(
                {'cotizador_concesionario_ids': [Command.link(equipos[equipo].id)]}))

        # --- Cotizaciones y oportunidades ---

        @rule(target=cotizaciones, actor=ACTOR, cliente=contactos)
        def cotizar(self, actor, cliente):
            vals = {'partner_id': cliente.id, 'pricelist_id': caso.pricelist.id, 'client_order_ref': f'PROP-{next(numero)}'}
            hecha, order = self._hacer(actor, 'cotizar', lambda: Order.with_user(usuarios[actor]).create(vals))
            return order.with_env(env) if hecha else multiple()

        @rule(actor=ACTOR, order=cotizaciones, contacto=contactos,
              campo=st.sampled_from(['partner_id', 'partner_invoice_id', 'partner_shipping_id']))
        def cambiar_contacto(self, actor, order, contacto, campo):
            self._hacer(actor, f'cambiar {campo}', lambda: order.with_user(usuarios[actor]).write({campo: contacto.id}))

        @rule(actor=ACTOR, order=cotizaciones, equipo=st.sampled_from(['A', 'B', 'interno']))
        def cambiar_equipo(self, actor, order, equipo):
            self._hacer(actor, 'cambiar equipo', lambda: order.with_user(usuarios[actor]).write(
                {'team_id': equipos[equipo].id}), order)

        @rule(actor=ACTOR, order=cotizaciones, vendedor=ACTOR)
        def cambiar_vendedor(self, actor, order, vendedor):
            self._hacer(actor, 'cambiar vendedor', lambda: order.with_user(usuarios[actor]).write(
                {'user_id': usuarios[vendedor].id}), order)

        @rule(target=oportunidades, actor=ACTOR, cliente=contactos)
        def crear_oportunidad(self, actor, cliente):
            vals = {'name': f'PROP-{next(numero)}', 'type': 'opportunity', 'partner_id': cliente.id}
            hecha, lead = self._hacer(actor, 'crear oportunidad', lambda: Lead.with_user(usuarios[actor]).create(vals))
            return lead.with_env(env) if hecha else multiple()

        @rule(actor=ACTOR, lead=oportunidades, equipo=st.sampled_from(['A', 'B', 'interno']))
        def cambiar_equipo_oportunidad(self, actor, lead, equipo):
            self._hacer(actor, 'cambiar equipo de oportunidad', lambda: lead.with_user(usuarios[actor]).write(
                {'team_id': equipos[equipo].id}))

        @rule(actor=ACTOR, lead=oportunidades, vendedor=ACTOR)
        def cambiar_vendedor_oportunidad(self, actor, lead, vendedor):
            self._hacer(actor, 'cambiar vendedor de oportunidad', lambda: lead.with_user(usuarios[actor]).write(
                {'user_id': usuarios[vendedor].id}))

        @rule(actor=ACTOR, order=cotizaciones, lead=oportunidades)
        def enlazar_oportunidad(self, actor, order, lead):
            self._hacer(actor, 'enlazar oportunidad', lambda: order.with_user(usuarios[actor]).write(
                {'opportunity_id': lead.id}))

        # --- Invariantes ---

        @invariant()
        def cotizaciones_por_rol(self):
            """Inv. 13 y 14: cada uno ve exactamente lo suyo."""
            _contactos, cotizaciones, oportunidades = self._todos()
            for actor in EXTERNOS + ('sup',):
                usuario = usuarios[actor]
                for registros in (cotizaciones, oportunidades):
                    if actor.startswith('v'):
                        esperado = registros.filtered(lambda r: r.user_id == usuario)
                    elif actor.startswith('l'):
                        esperado = registros.filtered(lambda r: usuario in (r.user_id | r.team_id.user_id))
                    else:
                        esperado = registros.filtered(
                            lambda r: usuario in (r.user_id | r.team_id.cotizador_supervisor_id))
                    assert set(ve(actor, registros).ids) == set(esperado.ids), \
                        f'{actor} no ve exactamente lo suyo en {registros._name}'

        @invariant()
        def contactos_de_lo_que_ve(self):
            """Inv. 13: todo contacto que aparece en una cotización u oportunidad que ve un externo."""
            contactos, cotizaciones, oportunidades = self._todos()
            for actor in EXTERNOS:
                visibles = ve(actor, contactos | cotizaciones.partner_id | cotizaciones.partner_invoice_id
                              | cotizaciones.partner_shipping_id | oportunidades.partner_id | contactos.parent_id)
                for order in ve(actor, cotizaciones):
                    for campo in ('partner_id', 'partner_invoice_id', 'partner_shipping_id'):
                        assert order[campo] <= visibles, f'{actor} ve en {order.client_order_ref} un {campo} ajeno'
                for lead in ve(actor, oportunidades):
                    assert lead.partner_id <= visibles, f'{actor} ve en {lead.name} un cliente ajeno'
            estadisticas['contactos controlados'] += 1

        @invariant()
        def desplegable_de_contactos_sin_error(self):
            """Inv. 13: el desplegable de un campo de contacto (p. ej. Cliente) abre para cada externo. Arma los nombres
            con `formatted_display_name`, que lee la empresa de cada contacto: no puede fallar por un contacto visible
            de una empresa que no ve (el vendedor de otro concesionario)."""
            for actor in EXTERNOS:
                env.invalidate_all()  # como un pedido nuevo
                Partner = env['res.partner'].with_user(usuarios[actor]).with_context(
                    res_partner_search_mode='customer', show_address=1, show_vat=True)
                Partner.web_name_search('', {'display_name': {}}, limit=200)
            env.invalidate_all()

        @invariant()
        def concesionario_del_equipo(self):
            """Inv. 15 (el resto, en _hacer(): un externo no deja su cotización en un equipo ajeno; el personal sí
            puede moverla)."""
            _contactos, cotizaciones, _oportunidades = self._todos()
            for order in cotizaciones:
                assert order.concesionario_id == order.team_id.concesionario_id

    return Visibilidad


@tagged('post_install', '-at_install')
@requiere_hypothesis
class TestPropiedadesVisibilidad(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        """Dos concesionarios (empresas con su equipo, su líder y un vendedor), un supervisor de zona del A, personal
        de Crucianelli, un equipo interno y clientes de cada uno y de la base."""
        super().setUpClass()

        def usuario(login, *grupos):
            return new_test_user(cls.env, login=login, groups=','.join(('base.group_user',) + grupos))

        cls.usuarios = {
            'vA': usuario('vendedor@conce-a.com.ar', 'sales_team.group_sale_salesman'),
            'lA': usuario('lider@conce-a.com.ar', 'cotizador.group_lider_concesionario'),
            'vB': usuario('vendedor@conce-b.com.ar', 'sales_team.group_sale_salesman'),
            'lB': usuario('lider@conce-b.com.ar', 'cotizador.group_lider_concesionario'),
            'sup': usuario('supervisor@crucianelli.com', 'cotizador.group_supervisor_zona'),
            'staff': usuario('gerente@crucianelli.com', 'sales_team.group_sale_salesman_all_leads'),
        }
        Partner = cls.env['res.partner']
        empresas = {}
        for letra in ('A', 'B'):
            empresa = Partner.create({'name': f'Concesionario {letra} SA', 'is_company': True, 'es_concesionario': True})
            equipo = empresa.concesionario_equipo_id
            equipo.write({'user_id': cls.usuarios[f'l{letra}'].id,
                          'member_ids': [Command.set(cls.usuarios[f'v{letra}'].ids)]})
            for clave in (f'v{letra}', f'l{letra}'):
                cls.usuarios[clave].partner_id.parent_id = empresa
            empresas[letra] = empresa
        empresas['A'].concesionario_supervisor_id = cls.usuarios['sup']
        cls.equipo_a = empresas['A'].concesionario_equipo_id
        cls.equipo_b = empresas['B'].concesionario_equipo_id
        cls.equipo_interno = cls.env['crm.team'].create({'name': 'Ventas Crucianelli',
                                                         'member_ids': [Command.set(cls.usuarios['staff'].ids)]})
        cls.contactos_base = (
            Partner.create({'name': 'Cliente de la base', 'is_company': True})
            | Partner.with_user(cls.usuarios['vA']).create({'name': 'Cliente de A', 'is_company': True})
            | Partner.with_user(cls.usuarios['lB']).create({'name': 'Cliente de B', 'is_company': True})
        )

    def test_visibilidad_en_secuencias_al_azar(self):
        self.assertIsNotNone(st, 'COTIZADOR_EXIGIR_HYPOTHESIS está activo y Hypothesis no está instalado')
        for clave in EXTERNOS:
            self.assertTrue(self.usuarios[clave]._cotizador_es_externo(), clave)
        estadisticas = Counter()
        run_state_machine_as_test(_maquina_de_estados(self, estadisticas), settings=ajustes(150, pasos=40))
        informar('Visibilidad', estadisticas)
        for operacion in ('crear cliente', 'crear contacto', 'colgar contacto', 'compartir cliente', 'cotizar',
                          'cambiar partner_id', 'cambiar partner_invoice_id', 'cambiar partner_shipping_id',
                          'cambiar equipo', 'cambiar vendedor', 'crear oportunidad', 'enlazar oportunidad',
                          'cambiar equipo de oportunidad', 'cambiar vendedor de oportunidad'):
            self.assertTrue(estadisticas[f'{operacion}: hecha'], f'nunca se hizo: {operacion}')
            if operacion not in ('compartir cliente', 'crear cliente'):
                self.assertTrue(estadisticas[f'{operacion}: rechazada'], f'nunca se rechazó: {operacion}')

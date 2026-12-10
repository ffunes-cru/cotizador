"""Niveles de usuario (issue #1): vendedor, líder de concesionario, supervisor de zona y gerencia."""
from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from .common import MATRIX_CSV, CotizadorCase


@tagged('post_install', '-at_install')
class TestNivelesUsuario(CotizadorCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._import(MATRIX_CSV)
        cls.pionera = cls._imported('modelo_pionera')

        def usuario(login, *grupos):
            return new_test_user(cls.env, login=login, groups=','.join(('base.group_user',) + grupos))

        cls.vendedor_a = usuario('vendedor_a', 'sales_team.group_sale_salesman')
        cls.vendedor_b = usuario('vendedor_b', 'sales_team.group_sale_salesman')
        cls.lider_a = usuario('lider_a', 'cotizador.group_lider_concesionario')
        cls.lider_b = usuario('lider_b', 'cotizador.group_lider_concesionario')
        # Supervisor y gerencia son personal de Crucianelli; vendedores y líderes, de los concesionarios (externos)
        cls.supervisor = usuario('supervisor@crucianelli.com', 'cotizador.group_supervisor_zona')
        cls.gerente = usuario('gerente@crucianelli.com', 'sales_team.group_sale_salesman_all_leads')

        Team = cls.env['crm.team']
        cls.conc_a = Team.create({'name': 'Concesionario A', 'user_id': cls.lider_a.id,
                                  'member_ids': [(6, 0, cls.vendedor_a.ids)],
                                  'cotizador_supervisor_id': cls.supervisor.id})
        cls.conc_b = Team.create({'name': 'Concesionario B', 'user_id': cls.lider_b.id,
                                  'member_ids': [(6, 0, cls.vendedor_b.ids)]})

        def cotizacion(usuario, equipo):
            return cls.env['sale.order'].create({'partner_id': cls.partner.id, 'pricelist_id': cls.pricelist.id,
                                                 'user_id': usuario.id, 'team_id': equipo.id})

        cls.cot_vendedor_a = cotizacion(cls.vendedor_a, cls.conc_a)
        cls.cot_lider_a = cotizacion(cls.lider_a, cls.conc_a)
        cls.cot_vendedor_b = cotizacion(cls.vendedor_b, cls.conc_b)
        cls.todas = cls.cot_vendedor_a | cls.cot_lider_a | cls.cot_vendedor_b

        def oportunidad(usuario, equipo):
            return cls.env['crm.lead'].create({'name': f'Oportunidad {usuario.login}', 'type': 'opportunity',
                                               'user_id': usuario.id, 'team_id': equipo.id})

        cls.op_vendedor_a = oportunidad(cls.vendedor_a, cls.conc_a)
        cls.op_vendedor_b = oportunidad(cls.vendedor_b, cls.conc_b)

    def _ve(self, usuario, registros):
        """Registros de `registros` que el usuario encuentra al buscar (aplica las reglas)."""
        return registros.with_user(usuario).search([('id', 'in', registros.ids)])

    def _empresas(self):
        """Enlaza los dos equipos con la empresa de su concesionario, como quedan con el módulo concesionarios."""
        Partner = self.env['res.partner']
        self.conc_a.concesionario_id = empresa_a = Partner.create({'name': 'Concesionario A SA', 'is_company': True})
        self.conc_b.concesionario_id = empresa_b = Partner.create({'name': 'Concesionario B SA', 'is_company': True})
        return empresa_a, empresa_b

    def test_concesionario_es_la_empresa_del_equipo_del_vendedor(self):
        """El concesionario de la cotización es la empresa, no el líder del equipo (issue #47)."""
        empresa_a, empresa_b = self._empresas()
        self.assertEqual(self.cot_vendedor_a.concesionario_id, empresa_a)
        # Odoo calcula el equipo a partir del vendedor: cambiar el vendedor cambia el concesionario
        cotizacion = self.env['sale.order'].create({'partner_id': self.partner.id, 'pricelist_id': self.pricelist.id,
                                                    'user_id': self.vendedor_a.id})
        self.assertEqual((cotizacion.team_id, cotizacion.concesionario_id), (self.conc_a, empresa_a))
        cotizacion.user_id = self.vendedor_b
        self.assertEqual((cotizacion.team_id, cotizacion.concesionario_id), (self.conc_b, empresa_b))
        concesionario_a = self.env['sale.order'].search([('concesionario_id', '=', empresa_a.id)])
        self.assertIn(self.cot_vendedor_a, concesionario_a)
        self.assertNotIn(self.cot_vendedor_b, concesionario_a)
        # La oportunidad muestra el mismo; un equipo interno no tiene concesionario
        self.assertEqual(self.op_vendedor_a.concesionario_id, empresa_a)
        self.conc_a.concesionario_id = False
        self.assertFalse(self.cot_vendedor_a.concesionario_id)

    def test_vendedor_solo_lo_suyo(self):
        self.assertEqual(self._ve(self.vendedor_a, self.todas), self.cot_vendedor_a)
        with self.assertRaises(AccessError):
            self.cot_lider_a.with_user(self.vendedor_a).read(['name'])

    def test_lider_todo_su_concesionario(self):
        self.assertEqual(self._ve(self.lider_a, self.todas), self.cot_vendedor_a | self.cot_lider_a)
        self.assertEqual(self._ve(self.lider_a, self.op_vendedor_a | self.op_vendedor_b), self.op_vendedor_a)
        # Edita lo de sus vendedores, también las líneas
        self.cot_vendedor_a.with_user(self.lider_a).write({'client_order_ref': 'REF-LIDER'})
        self.assertEqual(self.cot_vendedor_a.client_order_ref, 'REF-LIDER')
        self.op_vendedor_a.with_user(self.lider_a).write({'priority': '2'})
        with self.assertRaises(AccessError):
            self.cot_vendedor_b.with_user(self.lider_a).read(['name'])

    def test_supervisor_lee_su_zona_sin_editar(self):
        self.assertEqual(self._ve(self.supervisor, self.todas), self.cot_vendedor_a | self.cot_lider_a)
        self.assertEqual(self._ve(self.supervisor, self.op_vendedor_a | self.op_vendedor_b), self.op_vendedor_a)
        with self.assertRaises(AccessError):
            self.cot_vendedor_a.with_user(self.supervisor).write({'client_order_ref': 'X'})
        with self.assertRaises(AccessError):
            self.op_vendedor_a.with_user(self.supervisor).write({'priority': '2'})
        with self.assertRaises(AccessError):
            self.cot_vendedor_b.with_user(self.supervisor).read(['name'])

    def test_supervisor_crea_y_asigna_a_un_concesionario(self):
        Order = self.env['sale.order'].with_user(self.supervisor)
        propia = Order.create({'partner_id': self.partner.id, 'pricelist_id': self.pricelist.id,
                               'equipo_cotizado_id': self.pionera.id, 'team_id': self.conc_a.id})
        self.assertEqual(propia.user_id, self.supervisor)
        propia.write({'client_order_ref': 'MIA'})  # mientras es suya la edita
        oportunidad = propia.sudo().opportunity_id
        self.assertEqual(oportunidad.user_id, self.supervisor)

        # Asignarla al concesionario: pasa al líder y la oportunidad la sigue (sincronización con sudo)
        propia.write({'user_id': self.lider_a.id})
        self.assertEqual(oportunidad.user_id, self.lider_a)
        self.assertEqual(oportunidad.team_id, self.conc_a)
        self.assertIn(propia, self._ve(self.lider_a, propia))
        # Desde ahí el supervisor solo la ve
        self.assertEqual(propia.with_user(self.supervisor).read(['client_order_ref'])[0]['client_order_ref'], 'MIA')
        with self.assertRaises(AccessError):
            propia.write({'client_order_ref': 'OTRA'})

    def test_cambio_de_concesionario_actualiza_la_oportunidad(self):
        _empresa_a, empresa_b = self._empresas()
        cotizacion = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'pricelist_id': self.pricelist.id, 'equipo_cotizado_id': self.pionera.id,
            'user_id': self.vendedor_a.id, 'team_id': self.conc_a.id})
        cotizacion.write({'team_id': self.conc_b.id, 'user_id': self.vendedor_b.id})
        self.assertEqual(cotizacion.opportunity_id.team_id, self.conc_b)
        self.assertEqual(cotizacion.opportunity_id.concesionario_id, empresa_b)
        self.assertEqual(cotizacion.concesionario_id, empresa_b)

    def test_gerencia_ve_todo(self):
        self.assertEqual(self._ve(self.gerente, self.todas), self.todas)
        self.cot_vendedor_b.with_user(self.gerente).write({'client_order_ref': 'GERENCIA'})

    # --- El concesionario es la empresa (módulo concesionarios) ---------------------------------------------

    def test_el_supervisor_es_un_dato_del_concesionario(self):
        """El equipo del concesionario lee el supervisor de la empresa, y las reglas siguen mirando el equipo."""
        empresa = self.env['res.partner'].create({
            'name': 'Concesionario C', 'is_company': True, 'es_concesionario': True})
        equipo = empresa.concesionario_equipo_id
        self.assertFalse(equipo.cotizador_supervisor_id)
        empresa.concesionario_supervisor_id = self.supervisor
        self.assertEqual(equipo.cotizador_supervisor_id, self.supervisor)
        cotizacion = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'pricelist_id': self.pricelist.id,
            'user_id': self.vendedor_b.id, 'team_id': equipo.id})
        self.assertTrue(cotizacion.with_user(self.supervisor).search_count([('id', '=', cotizacion.id)]))
        # Cambiarlo desde el equipo lo cambia en la empresa
        equipo.cotizador_supervisor_id = False
        self.assertFalse(empresa.concesionario_supervisor_id)
        self.assertFalse(cotizacion.with_user(self.supervisor).search_count([('id', '=', cotizacion.id)]))
        # Un equipo interno guarda el suyo
        self.assertEqual(self.conc_a.cotizador_supervisor_id, self.supervisor)
        self.assertFalse(self.conc_a.concesionario_id)

    def test_migracion_enlaza_los_equipos_con_su_empresa(self):
        """Los equipos que ya existían quedan enlazados con la empresa del contacto de su líder."""
        Partner = self.env['res.partner']
        empresa_a = Partner.create({'name': 'Concesionario A SA', 'is_company': True})
        self.lider_a.partner_id.parent_id = empresa_a
        self.vendedor_a.partner_id.parent_id = empresa_a
        # La empresa de B ya la marcó posventa: tiene un equipo automático, con el líder sumado como miembro
        empresa_b = Partner.create({'name': 'Concesionario B SA', 'is_company': True})
        self.lider_b.partner_id.parent_id = empresa_b
        empresa_b.es_concesionario = True
        automatico = empresa_b.concesionario_equipo_id
        self.assertIn(self.lider_b, automatico.member_ids)

        self.assertEqual(self.env['crm.team']._cotizador_enlazar_concesionarios(), 2)
        self.assertEqual(self.conc_a.concesionario_id, empresa_a)
        self.assertTrue(empresa_a.es_concesionario)
        self.assertEqual(empresa_a.concesionario_supervisor_id, self.supervisor)
        self.assertEqual(empresa_a.concesionario_equipo_ids, self.conc_a)
        self.assertEqual(self.conc_b.concesionario_id, empresa_b)
        self.assertFalse(automatico.exists())
        self.assertEqual(self.vendedor_a._concesionarios(), empresa_a)
        # Volver a correrla no cambia nada
        self.assertEqual(self.env['crm.team']._cotizador_enlazar_concesionarios(), 0)

    def test_migracion_no_toca_equipos_internos_ni_en_uso(self):
        """Un líder sin empresa deja el equipo como interno; una empresa con un equipo en uso no se pisa."""
        self.assertEqual(self.env['crm.team']._cotizador_enlazar_concesionarios(), 0)
        empresa = self.env['res.partner'].create({'name': 'Concesionario A SA', 'is_company': True, 'es_concesionario': True})
        empresa.concesionario_equipo_id.user_id = self.vendedor_b
        self.lider_a.partner_id.parent_id = empresa
        self.assertEqual(self.env['crm.team']._cotizador_enlazar_concesionarios(), 0)
        self.assertFalse(self.conc_a.concesionario_id)

    def test_el_equipo_no_muestra_lo_que_no_se_usa(self):
        """Alias de correo, objetivo de facturación, asignación de leads y casillas del CRM: ocultos para todos."""
        Team = self.env['crm.team']
        formulario = etree.fromstring(Team.get_view(self.env.ref('sales_team.crm_team_view_form').id, 'form')['arch'])
        for expr in ("//label[@for='alias_name']", "//div[@name='alias_def']", "//field[@name='alias_contact']",
                     "//div[@name='options_active']", "//label[@for='invoiced_target']", "//div[@id='invoiced_target']",
                     "//button[@name='action_assign_leads']", "//group[@name='right']"):
            self.assertEqual(formulario.xpath(expr)[0].get('invisible'), '1', expr)
        for campo in ('user_id', 'concesionario_id', 'cotizador_supervisor_id', 'member_ids'):
            self.assertTrue(formulario.xpath(f"//field[@name='{campo}']"), campo)
        lista = etree.fromstring(Team.get_view(self.env.ref('sales_team.crm_team_view_tree').id, 'list')['arch'])
        self.assertEqual(lista.xpath("//field[@name='alias_id']")[0].get('column_invisible'), '1')

    def test_pantallas_y_menus_sin_lo_que_no_se_usa(self):
        """Quien no es administrador no ve facturación, marketing ni los menús que no se usan; el administrador, sí."""
        admin = new_test_user(self.env, login='admin_interfaz@crucianelli.com',
                              groups='base.group_user,cotizador.group_cotizador_manager')

        def vista(modelo, xmlid, usuario):
            return etree.fromstring(self.env[modelo].with_user(usuario).get_view(self.env.ref(xmlid).id, 'form')['arch'])

        def visibles(arch, expr):
            return [n for n in arch.xpath(expr) if n.get('invisible') not in ('1', 'True')]

        casos = (
            ('sale.order', 'sale.view_order_form',
             ("//button[@id='create_invoice']", "//field[@name='partner_invoice_id']", "//field[@name='payment_term_id']",
              "//field[@name='note']"),
             ("//field[@name='partner_id']", "//field[@name='validity_date']", "//field[@name='order_line']",
              "//button[@name='action_open_config_wizard']", "//field[@name='user_id']")),
            ('crm.lead', 'crm.crm_lead_view_form',
             ("//field[@name='probability']", "//page[@name='extra']", "//button[@name='action_schedule_meeting']"),
             ("//field[@name='expected_revenue']", "//field[@name='partner_id']", "//field[@name='description']")),
        )
        for modelo, xmlid, ocultos, quedan in casos:
            comun, completo = vista(modelo, xmlid, self.vendedor_a), vista(modelo, xmlid, admin)
            for expr in ocultos:
                self.assertFalse(visibles(comun, expr), f'{modelo} {expr}')
                self.assertTrue(completo.xpath(expr), f'{modelo} {expr} (administrador)')
            for expr in quedan:
                self.assertTrue(visibles(comun, expr), f'{modelo} {expr}')

        Menu = self.env['ir.ui.menu']
        por_facturar, cotizaciones = self.env.ref('sale.menu_sale_invoicing'), self.env.ref('sale.menu_sale_quotations')
        cargados = Menu.with_user(self.gerente).load_menus(False)
        self.assertNotIn(por_facturar.id, cargados)
        self.assertIn(cotizaciones.id, cargados)
        self.assertIn(por_facturar.id, Menu.with_user(admin).load_menus(False))

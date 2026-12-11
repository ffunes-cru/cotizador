"""@file
Usuarios externos (concesionarios): ven solo los clientes de su concesionario, nada sin vendedor de otros equipos y
ninguna cuenta bancaria (auditoría de seguridad 11/2026, security/cotizador_security.xml `rule_externo_*`)."""
from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestVisibilidadExternos(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.grupo_externo = cls.env.ref('cotizador.group_usuario_externo')

        def usuario(login, *grupos):
            return new_test_user(cls.env, login=login, groups=','.join(('base.group_user',) + grupos))

        cls.lider_a = usuario('lider@conce-a.com.ar', 'cotizador.group_lider_concesionario')
        cls.vendedor_a = usuario('vendedor@conce-a.com.ar', 'sales_team.group_sale_salesman')
        cls.lider_b = usuario('lider@conce-b.com.ar', 'cotizador.group_lider_concesionario')
        cls.interno = usuario('vendedor@crucianelli.com', 'sales_team.group_sale_salesman')
        Team = cls.env['crm.team']
        cls.equipo_a = Team.create({'name': 'Concesionario A', 'user_id': cls.lider_a.id,
                                    'member_ids': [Command.set(cls.vendedor_a.ids)]})
        cls.equipo_b = Team.create({'name': 'Concesionario B', 'user_id': cls.lider_b.id})
        # Base de clientes cargada por Crucianelli (la copia de SAP), con una cuenta bancaria
        cls.cliente_sap = cls.env['res.partner'].create({
            'name': 'Cliente de la base de Crucianelli', 'is_company': True, 'vat': '20123456789', 'street': 'Ruta 8 km 1'})
        cls.cuenta = cls.env['res.partner.bank'].create({'partner_id': cls.cliente_sap.id, 'acc_number': '0000003100000000000001'})

    def _ve(self, usuario, registro):
        return bool(registro.with_user(usuario).search_count([('id', '=', registro.id)]))

    # --- Quién es externo ---------------------------------------------------------------------------------------

    def test_externos_por_dominio_del_correo(self):
        for externo in (self.lider_a, self.vendedor_a, self.lider_b):
            self.assertIn(self.grupo_externo, externo.group_ids, externo.login)
        self.assertNotIn(self.grupo_externo, self.interno.group_ids)
        admin = new_test_user(self.env, login='admin@gmail.com', groups='base.group_user,base.group_system')
        self.assertNotIn(self.grupo_externo, admin.group_ids, 'a un administrador nunca se lo marca')
        sin_correo = self.env['res.users'].create({'name': 'Sin correo', 'login': 'sin_correo'})
        self.assertNotIn(self.grupo_externo, sin_correo.group_ids)

        self.env['ir.config_parameter'].sudo().set_param('cotizador.dominios_internos', 'crucianelli.com, @conce-c.com.ar')
        self.assertNotIn(self.grupo_externo, new_test_user(self.env, login='x@conce-c.com.ar').group_ids)

    def test_entran_al_menu_de_apps(self):
        """Los usuarios internos nuevos entran al menú de apps de web_responsive, no a Conversaciones; la acción inicial
        y lo que diga el alta se respetan (issue #55)."""
        if 'is_redirect_home' not in self.env['res.users']._fields:
            self.skipTest('web_responsive no está instalado')
        for usuario in (self.lider_a, self.vendedor_a, self.interno):
            self.assertTrue(usuario.is_redirect_home, usuario.login)
        Users = self.env['res.users']
        con_accion = Users.create({'name': 'Con acción', 'login': 'accion@crucianelli.com',
                                   'action_id': self.env.ref('crm.crm_lead_action_pipeline').id})
        sin_menu = Users.create({'name': 'Sin menú', 'login': 'sinmenu@crucianelli.com', 'is_redirect_home': False})
        portal = new_test_user(self.env, login='portal@campo.com.ar', groups='base.group_portal')
        self.assertFalse(con_accion.is_redirect_home or sin_menu.is_redirect_home or portal.is_redirect_home)
        # Apagarlo en el usuario se respeta
        self.vendedor_a.is_redirect_home = False
        self.vendedor_a.login = 'otro@conce-a.com.ar'
        self.assertFalse(self.vendedor_a.is_redirect_home)

    def test_quitar_el_grupo_a_mano_se_respeta(self):
        self.vendedor_a.write({'group_ids': [Command.unlink(self.grupo_externo.id)]})
        self.vendedor_a.write({'group_ids': [Command.link(self.env.ref('sales_team.group_sale_salesman').id)]})
        self.assertNotIn(self.grupo_externo, self.vendedor_a.group_ids)
        # Cambiar el correo vuelve a evaluar
        self.interno.login = 'vendedor@gmail.com'
        self.assertIn(self.grupo_externo, self.interno.group_ids)

    def test_portal_que_pasa_a_interno(self):
        portal = new_test_user(self.env, login='cliente@campo.com.ar', groups='base.group_portal')
        self.assertNotIn(self.grupo_externo, portal.group_ids)
        portal.write({'group_ids': [Command.unlink(self.env.ref('base.group_portal').id),
                                    Command.link(self.env.ref('base.group_user').id)]})
        self.assertIn(self.grupo_externo, portal.group_ids)

    # --- Contactos ----------------------------------------------------------------------------------------------

    def test_desplegable_con_el_vendedor_de_otro_concesionario(self):
        """El desplegable de Cliente arma los nombres con `formatted_display_name`. El vendedor de otro concesionario
        es un usuario interno (el externo ve su contacto) y su contacto cuelga de la empresa de ese concesionario, que
        el externo no ve: abrir el desplegable daba error de acceso. Ahora muestra el nombre de la empresa al lado,
        como el nombre común."""
        otro = self.env['res.partner'].create({'name': 'Concesionario Otro SA', 'is_company': True})
        vendedor = new_test_user(self.env, login='vendedor@conce-otro.com.ar', name='Vendedor Otro',
                                 groups='base.group_user,sales_team.group_sale_salesman')
        vendedor.partner_id.parent_id = otro
        self.assertFalse(self._ve(self.lider_a, otro))
        self.assertTrue(self._ve(self.lider_a, vendedor.partner_id))
        Partner = self.env['res.partner'].with_user(self.lider_a).with_context(
            res_partner_search_mode='customer', show_address=1, show_vat=True)
        self.env.invalidate_all()  # como un pedido nuevo
        resultado = Partner.web_name_search('Vendedor Otro', {'display_name': {}})
        self.assertEqual([r['id'] for r in resultado], vendedor.partner_id.ids)
        self.assertIn('Concesionario Otro SA', resultado[0]['__formatted_display_name'])

    def test_contacto_que_cambia_de_empresa_sigue_visible_en_sus_cotizaciones(self):
        """Si el contacto de una cotización pasa a otra empresa (lo hace el personal, u otro concesionario con quien
        está compartida), el concesionario de la cotización lo sigue viendo: se le comparte la empresa nueva."""
        contacto = self.env['res.partner'].create({'name': 'Encargado', 'parent_id': self.cliente_sap.id})
        self.cliente_sap.write({'cotizador_concesionario_ids': [Command.link(self.equipo_a.id)]})
        orden = self.env['sale.order'].with_user(self.lider_a).create({'partner_id': contacto.id})
        self.assertTrue(self._ve(self.lider_a, contacto))
        otra = self.env['res.partner'].create({'name': 'Otra empresa', 'is_company': True})
        contacto.parent_id = otra
        self.assertTrue(self._ve(self.lider_a, contacto), 'el concesionario perdió el cliente de su cotización')
        self.assertIn(self.equipo_a, otra.cotizador_concesionario_ids)
        self.assertEqual(orden.partner_id, contacto)
        # Un concesionario no le cambia la empresa a un contacto que usa otro: lo hace el personal
        self.cliente_sap.write({'cotizador_concesionario_ids': [Command.link(self.equipo_b.id)]})
        de_b = self.env['res.partner'].create({'name': 'Encargado B', 'parent_id': self.cliente_sap.id})
        self.env['sale.order'].with_user(self.lider_a).create({'partner_id': de_b.id})
        with self.assertRaisesRegex(AccessError, 'otro concesionario'):
            de_b.with_user(self.lider_b).write({'parent_id': False})

    def test_equipo_y_vendedor_solo_de_su_concesionario(self):
        """En la cotización y en la oportunidad, un externo elige y asigna solo equipos y vendedores de su
        concesionario: el servidor lo controla y los desplegables no ofrecen otros. El personal, sin filtro."""
        propio = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente A'})
        orden = self.env['sale.order'].with_user(self.vendedor_a).create({'partner_id': propio.id})
        lead = self.env['crm.lead'].with_user(self.vendedor_a).create({'name': 'Op A', 'type': 'opportunity',
                                                                        'partner_id': propio.id})
        for registro in (orden, lead):
            with self.assertRaisesRegex(AccessError, 'equipo de su concesionario'):
                registro.write({'team_id': self.equipo_b.id})
            with self.assertRaisesRegex(AccessError, 'vendedor de su concesionario'):
                registro.write({'user_id': self.lider_b.id})
            registro.write({'team_id': self.equipo_a.id, 'user_id': self.lider_a.id})  # los suyos, sí
            self.assertIn(self.equipo_b, registro.cotizador_equipo_vedado_ids)
            self.assertNotIn(self.equipo_a, registro.cotizador_equipo_vedado_ids)
            self.assertIn(self.lider_b, registro.cotizador_vendedor_vedado_ids)
            self.assertNotIn(self.vendedor_a, registro.cotizador_vendedor_vedado_ids)
            self.assertFalse(registro.with_user(self.interno).cotizador_equipo_vedado_ids)
        with self.assertRaisesRegex(AccessError, 'equipo de su concesionario'):
            self.env['crm.lead'].with_user(self.vendedor_a).create({'name': 'Op B', 'team_id': self.equipo_b.id})
        # El desplegable lo filtra: el formulario trae los vedados y el dominio los excluye
        for modelo, vista in (('sale.order', 'sale.view_order_form'), ('crm.lead', 'crm.crm_lead_view_form')):
            arch = self.env[modelo].with_user(self.vendedor_a).get_view(self.env.ref(vista).id, 'form')['arch']
            self.assertIn('cotizador_equipo_vedado_ids', arch, modelo)
            self.assertIn('cotizador_vendedor_vedado_ids', arch, modelo)

    def test_la_base_de_crucianelli_no_la_ven_los_externos(self):
        for externo in (self.lider_a, self.vendedor_a, self.lider_b):
            self.assertFalse(self._ve(externo, self.cliente_sap), externo.login)
        self.assertTrue(self._ve(self.interno, self.cliente_sap))

    def test_el_cliente_que_carga_un_externo_es_de_su_concesionario(self):
        cliente = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente de A', 'is_company': True})
        self.assertEqual(cliente.sudo().cotizador_concesionario_ids, self.equipo_a)
        self.assertTrue(self._ve(self.vendedor_a, cliente))
        self.assertTrue(self._ve(self.lider_a, cliente), 'el líder ve los clientes de sus vendedores')
        self.assertFalse(self._ve(self.lider_b, cliente))
        self.assertTrue(self._ve(self.interno, cliente))
        # Los contactos de ese cliente lo heredan
        contacto = self.env['res.partner'].with_user(self.lider_a).create({'name': 'Encargado', 'parent_id': cliente.id})
        self.assertTrue(self._ve(self.vendedor_a, contacto))
        self.assertFalse(self._ve(self.lider_b, contacto))

    def test_ve_al_personal_y_a_la_empresa(self):
        """Lo que aparece en sus cotizaciones (vendedor, seguidores, empresa) tiene que poder leerse."""
        visibles = self.env['res.partner'].with_user(self.lider_b).search([('id', 'in', (
            self.interno.partner_id | self.lider_a.partner_id | self.env.company.partner_id).ids)])
        self.assertEqual(len(visibles), 3)

    def test_un_externo_no_se_queda_con_clientes_ajenos(self):
        """Odoo no verifica la lectura al escribir un many2one: sin el control, poner un cliente ajeno en una
        cotización lo compartiría con su concesionario."""
        Order = self.env['sale.order'].with_user(self.lider_b)
        with self.assertRaises(AccessError):
            Order.create({'partner_id': self.cliente_sap.id})
        propia = Order.create({'partner_id': self.env['res.partner'].with_user(self.lider_b).create({'name': 'De B'}).id})
        with self.assertRaises(AccessError):
            propia.write({'partner_id': self.cliente_sap.id})
        with self.assertRaises(AccessError):
            self.env['res.partner'].with_user(self.lider_b).create({'name': 'Hijo', 'parent_id': self.cliente_sap.id})
        self.assertFalse(self.cliente_sap.cotizador_concesionario_ids)

    def test_un_externo_no_se_queda_con_clientes_ajenos_por_la_oportunidad(self):
        """Con una máquina la cotización sincroniza su oportunidad con sudo: el control va antes, no después."""
        maquina = self.env['product.template'].create({
            'name': 'Máquina de prueba', 'categ_id': self.env.ref('cotizador.cat_maquina').id})
        propio = self.env['res.partner'].with_user(self.lider_b).create({'name': 'De B'})
        orden = self.env['sale.order'].with_user(self.lider_b).create({
            'partner_id': propio.id, 'equipo_cotizado_id': maquina.id})
        self.assertTrue(orden.sudo().opportunity_id)
        with self.assertRaises(AccessError):
            orden.write({'partner_id': self.cliente_sap.id})
        self.assertFalse(self.cliente_sap.cotizador_concesionario_ids)
        self.assertFalse(self._ve(self.lider_b, self.cliente_sap))

    def test_un_externo_no_se_queda_con_oportunidades_ajenas(self):
        """Odoo no verifica la lectura al escribir un many2one: la oportunidad de otro concesionario no se toma."""
        cliente_a = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente de A'})
        ajena = self.env['crm.lead'].create({
            'name': 'Oportunidad de A', 'type': 'opportunity', 'partner_id': cliente_a.id,
            'user_id': self.vendedor_a.id, 'team_id': self.equipo_a.id})
        self.assertFalse(self._ve(self.lider_b, ajena))
        propio = self.env['res.partner'].with_user(self.lider_b).create({'name': 'De B'})
        Order = self.env['sale.order'].with_user(self.lider_b)
        with self.assertRaises(AccessError):
            Order.create({'partner_id': propio.id, 'opportunity_id': ajena.id})
        propia = Order.create({'partner_id': propio.id})
        with self.assertRaises(AccessError):
            propia.write({'opportunity_id': ajena.id})
        self.assertEqual(ajena.partner_id, cliente_a)
        self.assertEqual(ajena.team_id, self.equipo_a)

    def test_un_externo_no_cambia_los_concesionarios(self):
        cliente = self.env['res.partner'].with_user(self.lider_a).create({'name': 'Cliente de A'})
        with self.assertRaises(AccessError):
            cliente.with_user(self.lider_a).write({'cotizador_concesionario_ids': [Command.link(self.equipo_b.id)]})
        with self.assertRaises(AccessError):
            self.env['res.partner'].with_user(self.lider_a).create({
                'name': 'Otro', 'cotizador_concesionario_ids': [Command.link(self.equipo_b.id)]})

    def test_una_cotizacion_de_crucianelli_comparte_el_cliente_con_su_concesionario(self):
        self.assertFalse(self._ve(self.lider_a, self.cliente_sap))
        self.env['sale.order'].create({'partner_id': self.cliente_sap.id, 'user_id': self.vendedor_a.id,
                                       'team_id': self.equipo_a.id})
        self.assertTrue(self._ve(self.lider_a, self.cliente_sap))
        self.assertTrue(self._ve(self.vendedor_a, self.cliente_sap))
        self.assertFalse(self._ve(self.lider_b, self.cliente_sap))

    def test_el_externo_abre_su_cotizacion(self):
        cliente = self.env['res.partner'].with_user(self.vendedor_a).create({'name': 'Cliente de A'})
        orden = self.env['sale.order'].with_user(self.vendedor_a).create({'partner_id': cliente.id})
        datos = orden.with_user(self.vendedor_a).web_read({
            'partner_id': {'fields': {'display_name': {}}}, 'partner_invoice_id': {'fields': {'display_name': {}}},
            'user_id': {'fields': {'display_name': {}}}, 'team_id': {'fields': {'display_name': {}}},
            'company_id': {'fields': {'display_name': {}}}, 'concesionario_id': {'fields': {'display_name': {}}},
        })[0]
        self.assertEqual(datos['partner_id']['display_name'], 'Cliente de A')
        self.assertEqual(datos['team_id']['id'], self.equipo_a.id)

    # --- Alta de clientes: CUIT y datos mínimos ------------------------------------------------------------------

    def test_cuit_repetido_en_su_concesionario(self):
        Partner = self.env['res.partner']
        Partner.with_user(self.vendedor_a).create({'name': 'Agro SA', 'is_company': True, 'vat': '30-71234567-1'})
        with self.assertRaisesRegex(ValidationError, 'Agro SA'):
            Partner.with_user(self.lider_a).create({'name': 'Agro', 'is_company': True, 'vat': '30712345671'})
        otro = Partner.with_user(self.lider_a).create({'name': 'Otro', 'is_company': True, 'vat': '30-99999999-1'})
        with self.assertRaisesRegex(ValidationError, 'Agro SA'):
            otro.with_user(self.lider_a).write({'vat': '30 71234567 1'})
        with self.assertRaises(ValidationError, msg='dos iguales en el mismo alta'):
            Partner.with_user(self.lider_a).create([{'name': 'X', 'vat': '20111111112'}, {'name': 'Y', 'vat': '20111111112'}])
        # Un contacto de la empresa copia su CUIT: no cuenta como repetido
        Partner.with_user(self.lider_a).create({'name': 'Encargado', 'parent_id': otro.id})

    def test_cuit_de_otro_concesionario_o_de_crucianelli_no_se_avisa(self):
        """Avisar sería revelar que el cliente existe en otro lado: cada concesionario carga su ficha."""
        Partner = self.env['res.partner']
        de_a = Partner.with_user(self.lider_a).create({'name': 'Agro SA', 'is_company': True, 'vat': '30712345671'})
        de_b = Partner.with_user(self.lider_b).create({'name': 'Agro', 'is_company': True, 'vat': '30712345671'})
        de_b_sap = Partner.with_user(self.lider_b).create({'name': 'Igual a SAP', 'vat': self.cliente_sap.vat})
        self.assertFalse(self._ve(self.lider_b, de_a))
        self.assertTrue(de_b and de_b_sap)
        # El personal de Crucianelli no tiene el control
        Partner.with_user(self.interno).create({'name': 'Agro (interno)', 'vat': '30712345671'})

    def test_formulario_de_alta_reducido(self):
        def campos(usuario):
            """Campos que se ven en el formulario (Odoo deja algunos ocultos porque otros campos los usan)."""
            arch = self.env['res.partner'].with_user(usuario).get_views([(False, 'form')])['views']['form']['arch']
            return {f.get('name') for f in etree.fromstring(arch).iter('field') if f.get('invisible') not in ('1', 'True')}

        externo, interno = campos(self.vendedor_a), campos(self.interno)
        for campo in ('name', 'vat', 'email', 'phone', 'city', 'state_id'):
            self.assertIn(campo, externo)
        for campo in ('street', 'zip', 'comment', 'category_id', 'child_ids', 'cotizador_concesionario_ids'):
            self.assertNotIn(campo, externo)
            self.assertIn(campo, interno)
        # Lo que no se usa (sitio web, idioma…) no lo ve nadie que no sea administrador (módulo concesionarios)
        self.assertNotIn('website', externo | interno)

    def test_analisis_de_ventas_por_cuit(self):
        """Dos fichas del mismo cliente (una por concesionario) suman juntas agrupando por CUIT."""
        producto = self.env['product.product'].create({'name': 'Sembradora', 'list_price': 100})
        for usuario, cuit in ((self.lider_a, '30-71234567-1'), (self.lider_b, '30712345671')):
            cliente = self.env['res.partner'].with_user(usuario).create({'name': 'Agro', 'vat': cuit})
            self.env['sale.order'].with_user(usuario).create({
                'partner_id': cliente.id, 'order_line': [Command.create({'product_id': producto.id})]})
        self.env.flush_all()
        grupos = self.env['sale.report']._read_group(
            [('product_id', '=', producto.id)], ['cotizador_cuit'], ['price_subtotal:sum', 'partner_id:count_distinct'])
        self.assertEqual(grupos, [('30712345671', 200.0, 2)])

    # --- Cuentas bancarias, cotizaciones y oportunidades sin vendedor -------------------------------------------------

    def test_cuentas_bancarias(self):
        for externo in (self.lider_a, self.vendedor_a):
            self.assertFalse(self.env['res.partner.bank'].with_user(externo).search_count([]), externo.login)
        self.assertTrue(self._ve(self.interno, self.cuenta))

    def test_sin_vendedor_solo_de_su_concesionario(self):
        """La tienda web crea cotizaciones sin vendedor: la regla estándar se las mostraría a cualquier vendedor."""
        web = self.env['sale.order'].create({'partner_id': self.cliente_sap.id, 'user_id': False})
        self.assertFalse(web.user_id)
        self.assertFalse(self._ve(self.vendedor_a, web))
        self.assertFalse(self._ve(self.lider_b, web))
        self.assertTrue(self._ve(self.interno, web), 'el personal de Crucianelli sigue viéndolas')
        self.assertFalse(self.env['sale.order.line'].with_user(self.vendedor_a).search_count([('order_id', '=', web.id)]))

        sin_vendedor_de_a = self.env['sale.order'].create({'partner_id': self.cliente_sap.id, 'user_id': False,
                                                           'team_id': self.equipo_a.id})
        self.assertTrue(self._ve(self.lider_a, sin_vendedor_de_a))
        self.assertFalse(self._ve(self.lider_b, sin_vendedor_de_a))

        lead = self.env['crm.lead'].create({'name': 'Solicitud web', 'user_id': False, 'team_id': False})
        self.assertFalse(self._ve(self.vendedor_a, lead))
        self.assertTrue(self._ve(self.interno, lead))

    # --- Migración ---------------------------------------------------------------------------------------------------

    def test_migracion_datos_anteriores(self):
        """Antes de la regla: usuarios sin marcar y clientes sin concesionario."""
        orden = self.env['sale.order'].create({'partner_id': self.cliente_sap.id, 'user_id': self.lider_b.id,
                                               'team_id': self.equipo_b.id})
        self.cliente_sap.cotizador_concesionario_ids = False
        self.lider_b.write({'group_ids': [Command.unlink(self.grupo_externo.id)]})

        self.assertEqual(self.env['res.users'].search([('share', '=', False)])._cotizador_marcar_externos(), self.lider_b)
        self.assertGreaterEqual(self.env['res.partner']._cotizador_compartir_existentes(), 1)
        self.assertEqual(self.cliente_sap.cotizador_concesionario_ids, orden.team_id)
        self.assertTrue(self._ve(self.lider_b, self.cliente_sap))

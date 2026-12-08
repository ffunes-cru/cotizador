"""@file
Pantallas y menús de Ventas y CRM sin lo que el cotizador no usa: queda solo para los administradores.

El mecanismo es del módulo `concesionarios` (models/interfaz.py): cada modelo lista lo que reserva para el
*Administrador de Concesionarios* (lo es el *Administrador del Configurador*) y lo que no existe se ignora.
Acá van las listas de la cotización, la oportunidad y los menús. Para volver a mostrar algo, se saca de su lista.

El equipo de ventas lo cargan solo administradores: lo que no se usa ahí se oculta para todos, en
views/crm_team_view.xml.
"""
from odoo import api, models

## Cotización: no se factura ni se cobra en Odoo, y la condición de pago es el plan de pago.
COTIZACION_SOLO_ADMIN = (
    "//button[@id='create_invoice']",                          # Crear factura
    "//button[@id='create_invoice_percentage']",
    "//button[@name='action_view_invoice']",                   # contador Facturas
    "//button[@name='payment_action_capture']",                # Capturar transacción
    "//button[@name='payment_action_void']",                   # Transacción nula
    "//button[@name='action_recovery_email_send']",            # correo de recuperación del carrito
    "//field[@name='partner_invoice_id']",                     # Dirección de factura
    "//field[@name='partner_shipping_id']",                    # Dirección de entrega
    "//field[@name='payment_term_id']",                        # Términos de pago
    "//field[@name='note']",                                   # Términos y condiciones (están las Condiciones Generales)
    "//page[@name='pdf_quote_builder']",                       # Creador de cotizaciones
)

## Oportunidad: sin marketing, reuniones ni probabilidad.
OPORTUNIDAD_SOLO_ADMIN = (
    "//button[@name='iap_enrich']",                            # Enriquecer
    "//button[@name='action_schedule_meeting']",               # Reunión
    "//button[@name='action_redirect_to_page_views']",         # Visitas a página
    "//button[@name='action_show_potential_duplicates']",      # Leads similares
    "//label[@for='probability']/..",                          # Probabilidad (todo su bloque)
    "//page[@name='extra']",                                   # Información adicional (campaña, medio, origen)
    "//field[@name='website']",                                # Sitio web
    "//field[@name='lang_id']",                                # Idioma
    "//field[@name='function']",                               # Puesto de trabajo
)

## Menús de Ventas y CRM que no se usan.
MENUS_SOLO_ADMIN = (
    'sale.menu_sale_invoicing',                                # Ventas › Por facturar
    'sale.product_menu_catalog',                               # Ventas › Productos
    'crm.crm_lead_menu_my_activities',                         # CRM › Mis actividades
    'sale_crm.sale_order_menu_quotations_crm',                 # CRM › Mis cotizaciones (están en Ventas)
    'crm.sales_team_menu_team_pipeline',                       # CRM › Equipos
    'crm.res_partner_menu_customer',                           # CRM › Clientes (están en Ventas)
    'crm.crm_menu_forecast',                                   # CRM › Reportes › Pronóstico
    'crm.crm_opportunity_report_menu_lead',                    # CRM › Reportes › Leads
    'crm.crm_activity_report_menu',                            # CRM › Reportes › Actividades
)


class SaleOrderInterfaz(models.Model):
    """Cotización sin lo que no se usa."""
    _inherit = 'sale.order'

    @api.model
    def _concesionarios_solo_admin(self):
        """@return Lo reservado para administradores en la cotización."""
        elementos = super()._concesionarios_solo_admin()
        elementos['form'] = [*elementos.get('form', ()), *COTIZACION_SOLO_ADMIN]
        return elementos


class CrmLeadInterfaz(models.Model):
    """Oportunidad sin lo que no se usa."""
    _inherit = 'crm.lead'

    @api.model
    def _concesionarios_solo_admin(self):
        """@return Lo reservado para administradores en la oportunidad."""
        elementos = super()._concesionarios_solo_admin()
        elementos['form'] = [*elementos.get('form', ()), *OPORTUNIDAD_SOLO_ADMIN]
        return elementos


class IrUiMenuInterfaz(models.Model):
    """Menús de Ventas y CRM sin lo que no se usa."""
    _inherit = 'ir.ui.menu'

    @api.model
    def _concesionarios_menus_solo_admin(self):
        """@return Identificadores de los menús reservados para administradores, con los de Ventas y CRM."""
        return super()._concesionarios_menus_solo_admin() + list(MENUS_SOLO_ADMIN)

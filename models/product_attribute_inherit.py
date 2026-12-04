"""@file
Atributos y valores de atributo: opciones de visualización y cantidad para accesorios."""
from odoo import _, api, fields, models

from .sembradora_import_wizard import first_number


class ProductAttributeInherit(models.Model):
    """Atributo (`product.attribute`): cómo se muestra en el configurador y en la cotización."""
    _inherit = 'product.attribute'

    show_incompatible_alternatives = fields.Boolean(
        string='Mostrar Alternativas Incompatibles',
        default=True,
        help='Si está activo, se mostraran las alternativas incompatibles en el wizard de configuración.')
    show_in_description = fields.Boolean(
        string='Mostrar en Descripción',
        default=True,
        help='Si está activo, este atributo aparecerá en la descripción de la línea '
             'al confirmar la configuración en la cotización. '
             'Si está desactivado, la línea se ocultará en el wizard cuando sea opción única.')


class ProductAttributeValue(models.Model):
    """Valor de atributo (`product.attribute.value`): número para los accesorios por cantidad.

    Ejemplo: el valor "16 Líneas" guarda `cotizador_qty = 16`; un accesorio cuya categoría tiene
    ese atributo como *Atributo de Cantidad* se cotiza 16 veces
    (ver sembradora.config.rel._get_accessory_offer()).
    """
    _inherit = 'product.attribute.value'

    cotizador_qty = fields.Float(
        string='Cantidad (Cotizador)',
        help='Multiplicador de los accesorios que se cotizan por este atributo (categoría con '
             'Atributo de Cantidad). El importador lo toma del número del valor: "16 Líneas" → 16.')

    @api.onchange('name')
    def _onchange_name_cotizador_qty(self):
        """Avisa si el número del nombre ya no coincide con *Cantidad (Cotizador)*.

        El importador toma la cantidad del número del valor; al renombrarlo a mano
        ("16 Líneas" → "18 Líneas") la cantidad no cambia sola.

        @return Aviso de Odoo (`{'warning': {...}}`) si no coinciden; si no, None.
        """
        number = first_number(self.name)
        if self.cotizador_qty and number is not None and number != self.cotizador_qty:
            return {'warning': {
                'title': _("Revise la Cantidad (Cotizador)"),
                'message': _(
                    "El valor \"%(name)s\" tiene Cantidad (Cotizador) %(qty)g. Si la cantidad cambió, "
                    "corríjala en esta fila: los accesorios que se cotizan por este atributo usan ese número.",
                    name=self.name, qty=self.cotizador_qty),
            }}

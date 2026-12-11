"""@file
Nota de Venta (issue #27): lo que se completa en un pedido después de que el cliente lo confirma.

- **Cálculo de la Nota de Venta** (issue #45): un cálculo aparte del pedido del cliente, que no cambia. Va
  en cascada, cada paso sobre el resultado del anterior: precio de lista de la cotización (el subtotal de
  productos) → descuentos y recargos de la operación en porcentaje, en el orden de la lista → los de monto
  fijo → recargo o descuento del plan de pago → bonificación del concesionario = Sub Total Costo
  Concesionario. El IVA se reduce en la misma proporción y se suma al final. El plan de pago es el mismo
  de la cotización; la cotización impresa lo sigue aplicando como antes.
- **Bonificaciones** (`cotizador.bonificacion`): la lista de opciones la carga el administrador. Los
  porcentajes son datos comerciales: van en la base, nunca en el código ni en los datos del módulo.
- **Anexo técnico**: datos de la máquina y del tractor que se piden según el modelo. Cada máquina tiene
  una plantilla (`cotizador.anexo.plantilla`) con sus preguntas, guardadas como propiedades de Odoo
  (`fields.Properties`): se agregan y cambian desde la pantalla, sin programar.

- **Factura de Comisión** (issue #46): el concesionario carga el *Monto a Facturar a Cliente*; la comisión es
  ese monto menos el Costo Concesionario con IVA, y nunca puede ser negativa (_check_nv_comision()).

La solapa y la impresión son para el personal de Crucianelli: los usuarios externos (concesionarios) no
ven la solapa ni la lista de bonificaciones, y no pueden escribir esos campos. De la Nota de Venta ven solo la
solapa de la comisión: el monto que cargan, su costo con IVA y la comisión, sin el desglose. El anexo técnico lo puede
completar quien edita el pedido. Nada de esto sale en la cotización del cliente ni en el portal.
"""
import re

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

def formato_porcentaje(valor):
    """Porcentaje para mostrar en la Nota de Venta (issue #44): hasta dos decimales, con coma y sin ceros de más.

    @param valor Porcentaje (5 es 5 %).
    @return Texto como `5%`, `2,5%` o `-5%`.
    """
    texto = f'{valor:.2f}'.rstrip('0').rstrip('.').replace('.', ',')
    return f"{'0' if texto in ('', '-0') else texto}%"


## Campos de la Nota de Venta que solo escribe el personal de Crucianelli, con el pedido confirmado.
NV_FIELDS = {'nv_bonificacion_id', 'nv_ajuste_ids'}
## Totales de la Nota de Venta (sale.order._nv_calculo()).
NV_TOTALES = ('nv_precio_lista', 'nv_importe_ajustes', 'nv_importe_plan', 'nv_importe_bonificacion', 'nv_neto',
              'nv_iva', 'nv_total')
## Campos que se completan solo con el pedido confirmado.
CONFIRMED_ONLY_FIELDS = NV_FIELDS | {'anexo_tecnico', 'nv_monto_cliente'}


def _anexo_opcion(prop, valor):
    """@param prop Propiedad de tipo lista de opciones.
    @param valor Clave elegida.
    @return Texto de la opción."""
    return dict(prop.get('selection') or []).get(valor, '')


def _anexo_etiquetas(prop, valor):
    """@param prop Propiedad de tipo etiquetas.
    @param valor Claves elegidas.
    @return Textos de las etiquetas, separados por coma."""
    etiquetas = {tag[0]: tag[1] for tag in prop.get('tags') or []}
    return ', '.join(etiquetas.get(key, '') for key in valor)


def _anexo_registro(_prop, valor):
    """@param _prop Propiedad de tipo many2one (no se usa).
    @param valor Par (id, nombre).
    @return Nombre del registro."""
    return valor[1] if isinstance(valor, (list, tuple)) else ''


def _anexo_registros(_prop, valor):
    """@param _prop Propiedad de tipo many2many (no se usa).
    @param valor Lista de pares (id, nombre).
    @return Nombres, separados por coma."""
    return ', '.join(item[1] for item in valor)


## Cómo se imprime el valor de cada tipo de pregunta del anexo (los demás tipos, como texto).
ANEXO_FORMATOS = {
    'selection': _anexo_opcion,
    'tags': _anexo_etiquetas,
    'many2one': _anexo_registro,
    'many2many': _anexo_registros,
}


class CotizadorBonificacion(models.Model):
    """Opción de bonificación del concesionario (`cotizador.bonificacion`), cargada por el administrador."""
    _name = 'cotizador.bonificacion'
    _description = 'Bonificación del Concesionario'
    _order = 'sequence, id'

    name = fields.Char(string='Nombre', required=True)
    sequence = fields.Integer(default=10)
    porcentaje = fields.Float(string='Porcentaje', required=True,
                              help='Porcentaje del precio de lista que se le bonifica al concesionario.')
    active = fields.Boolean(default=True)

    @api.constrains('porcentaje')
    def _check_porcentaje(self):
        """El porcentaje va entre 0 y 100.

        @throws ValidationError Si está fuera de ese rango.
        """
        for bonificacion in self:
            if not 0 <= bonificacion.porcentaje <= 100:
                raise ValidationError(_("El porcentaje de la bonificación va entre 0 y 100."))
        # Cambiar el porcentaje cambia el costo de los pedidos que la usan: tampoco puede dejar negativa una comisión
        self.env['sale.order'].sudo().search([
            ('nv_bonificacion_id', 'in', self.ids), ('state', '=', 'sale'), ('nv_monto_cliente', '!=', 0),
        ])._check_nv_comision()


class CotizadorNvAjuste(models.Model):
    """Descuento o recargo de la operación en la Nota de Venta (`cotizador.nv.ajuste`).

    En cascada (issue #45): cada porcentaje se aplica sobre el resultado del anterior, en el orden de la
    lista, y los montos fijos van al final (sale.order._nv_cascada_ajustes()). No es una línea del pedido:
    no cambia lo que confirmó el cliente.
    """
    _name = 'cotizador.nv.ajuste'
    _description = 'Descuento o Recargo de la Nota de Venta'
    _order = 'sequence, id'

    order_id = fields.Many2one('sale.order', string='Pedido', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string='Descripción', required=True)
    tipo = fields.Selection([('descuento', 'Descuento'), ('recargo', 'Recargo')], string='Tipo',
                            required=True, default='descuento')
    tipo_calculo = fields.Selection([('porcentaje', 'Porcentaje'), ('monto', 'Monto fijo')], string='Cálculo',
                                    required=True, default='porcentaje')
    porcentaje = fields.Float(string='Porcentaje',
                              help='Sobre el resultado del ajuste anterior; el primero, sobre el precio de lista.')
    monto = fields.Monetary(string='Monto fijo', currency_field='currency_id')
    currency_id = fields.Many2one(related='order_id.currency_id')
    importe = fields.Monetary(string='Importe', compute='_compute_importe', currency_field='currency_id',
                              help='Importe del ajuste: negativo si es un descuento.')
    porcentaje_texto = fields.Char(string='%', compute='_compute_porcentaje_texto',
                                   help='El porcentaje aplicado, para mostrar (issue #44). Vacío en un monto fijo.')

    @api.depends('tipo', 'tipo_calculo', 'porcentaje', 'monto', 'sequence', 'order_id.amount_subtotal_productos',
                 'order_id.nv_ajuste_ids.tipo', 'order_id.nv_ajuste_ids.tipo_calculo',
                 'order_id.nv_ajuste_ids.porcentaje', 'order_id.nv_ajuste_ids.sequence')
    def _compute_importe(self):
        """Importe con signo, en la cascada de los ajustes del pedido (sale.order._nv_cascada_ajustes())."""
        for order in self.order_id:
            importes, _resto = order._nv_cascada_ajustes()
            for ajuste in self.filtered(lambda a: a.order_id == order):
                ajuste.importe = importes.get(ajuste, 0.0)
        (self - self.filtered('order_id')).importe = 0.0

    @api.depends('tipo_calculo', 'porcentaje')
    def _compute_porcentaje_texto(self):
        """Porcentaje aplicado (formato_porcentaje()); un monto fijo no tiene."""
        for ajuste in self:
            ajuste.porcentaje_texto = (formato_porcentaje(ajuste.porcentaje)
                                       if ajuste.tipo_calculo == 'porcentaje' else False)

    @api.constrains('tipo', 'tipo_calculo', 'porcentaje', 'monto', 'sequence')
    def _check_nv_comision(self):
        """Un ajuste no puede dejar negativa la Factura de Comisión (sale.order._check_nv_comision())."""
        self.order_id._check_nv_comision()

    def unlink(self):
        """Borra; quitar un descuento tampoco puede dejar negativa la comisión (sale.order._check_nv_comision()).

        @return True.
        """
        orders = self.order_id
        res = super().unlink()
        orders._check_nv_comision()
        return res

    @api.constrains('order_id')
    def _check_pedido_confirmado(self):
        """Los ajustes de la Nota de Venta se cargan con el pedido confirmado.

        @throws ValidationError Si el pedido no está confirmado.
        """
        for ajuste in self:
            if ajuste.order_id.state != 'sale':
                raise ValidationError(_("La Nota de Venta se completa después de confirmar el pedido."))


class CotizadorAnexoPlantilla(models.Model):
    """Plantilla del anexo técnico (`cotizador.anexo.plantilla`): las preguntas de uno o más modelos.

    Las preguntas son la definición de propiedades `anexo_definicion`; los pedidos de las máquinas que usan
    la plantilla las muestran en `sale.order.anexo_tecnico`. Se editan desde un pedido confirmado (ícono de
    engranaje del anexo), con permiso de escritura sobre la plantilla.
    """
    _name = 'cotizador.anexo.plantilla'
    _description = 'Plantilla del Anexo Técnico'
    _order = 'name'

    name = fields.Char(string='Nombre', required=True)
    active = fields.Boolean(default=True)
    anexo_definicion = fields.PropertiesDefinition(string='Preguntas del Anexo')
    modelo_ids = fields.One2many('product.template', 'cotizador_anexo_plantilla_id', string='Máquinas')


class ProductTemplateAnexo(models.Model):
    """Máquina (`product.template`): su plantilla de anexo técnico."""
    _inherit = 'product.template'

    cotizador_anexo_plantilla_id = fields.Many2one(
        'cotizador.anexo.plantilla', string='Anexo Técnico', ondelete='restrict',
        help='Preguntas del anexo técnico que se completan en el pedido confirmado de esta máquina.')


class SaleOrderNotaVenta(models.Model):
    """Pedido (`sale.order`): cálculo de la Nota de Venta y anexo técnico."""
    _inherit = 'sale.order'

    nv_numero = fields.Char(string='Número de Nota de Venta', compute='_compute_nv_numero')
    nv_bonificacion_id = fields.Many2one(
        'cotizador.bonificacion', string='Bonificación del Concesionario', copy=False, ondelete='restrict',
        help='La que le corresponde al concesionario en esta operación. Obligatoria para imprimir la Nota de Venta.')
    nv_ajuste_ids = fields.One2many('cotizador.nv.ajuste', 'order_id', string='Descuentos y Recargos de la Operación',
                                    copy=False)
    nv_plan = fields.Text(string='Condición de Pago', compute='_compute_nv_plan',
                          help='El plan de pago elegido en la cotización o en el pedido.')
    nv_plan_pct = fields.Float(string='Recargo o Descuento del Plan (%)', compute='_compute_nv_plan')
    nv_plan_pct_texto = fields.Char(string='Recargo o Descuento del Plan', compute='_compute_nv_plan',
                                    help='Porcentaje del plan de pago: negativo si es un descuento (issue #44).')
    nv_bonificacion_pct_texto = fields.Char(string='Porcentaje de la Bonificación',
                                            compute='_compute_nv_bonificacion_pct_texto')
    nv_precio_lista = fields.Monetary(string='Precio de Lista', compute='_compute_nv_totales',
                                      help='Subtotal de productos de la cotización, sin descuentos.')
    nv_importe_ajustes = fields.Monetary(string='Descuentos y Recargos', compute='_compute_nv_totales')
    nv_importe_plan = fields.Monetary(string='Plan de Pago', compute='_compute_nv_totales',
                                      help='Recargo o descuento del plan, sobre el resultado de los ajustes.')
    nv_importe_bonificacion = fields.Monetary(string='Bonificación', compute='_compute_nv_totales',
                                              help='Sobre el resultado del plan de pago.')
    nv_neto = fields.Monetary(string='Sub Total Costo Concesionario', compute='_compute_nv_totales',
                              help='El neto de la Nota de Venta: el resultado de la cascada, sin IVA.')
    nv_iva = fields.Monetary(string='IVA de la Nota de Venta', compute='_compute_nv_totales')
    nv_total = fields.Monetary(string='Total con IVA', compute='_compute_nv_totales')
    nv_monto_cliente = fields.Monetary(
        string='Monto a Facturar a Cliente', copy=False, tracking=True,
        help='Lo carga el concesionario con el pedido confirmado. La Factura de Comisión es este monto menos el '
             'Costo Concesionario con IVA, y no puede ser negativa (issue #46).')
    nv_costo_con_iva = fields.Monetary(
        string='Costo Concesionario con IVA', compute='_compute_nv_comision',
        help='El Total con IVA de la Nota de Venta. Lo ve también el concesionario, sin el desglose.')
    nv_comision = fields.Monetary(string='Factura de Comisión', compute='_compute_nv_comision',
                                  help='Monto a Facturar a Cliente menos el Costo Concesionario con IVA.')

    cotizador_anexo_plantilla_id = fields.Many2one(
        'cotizador.anexo.plantilla', string='Plantilla del Anexo', copy=False, ondelete='restrict',
        help='Se toma de la máquina al confirmar el pedido.')
    anexo_tecnico = fields.Properties(string='Anexo Técnico', definition='cotizador_anexo_plantilla_id.anexo_definicion',
                                      copy=False)

    @api.depends('name')
    def _compute_nv_numero(self):
        """Número de la Nota de Venta: `NV` y los dígitos del pedido (S00324 → NV 00324)."""
        for order in self:
            order.nv_numero = f"NV {re.sub(r'[^0-9]', '', order.name or '')}"

    @api.depends('order_line.is_plan_pago', 'order_line.name', 'order_line.cotizador_pct', 'order_line.display_type')
    def _compute_nv_plan(self):
        """Plan de pago del pedido: el texto de su sección y de su línea, y su porcentaje."""
        for order in self:
            plan = order.order_line.filtered('is_plan_pago').sorted(lambda l: (l.sequence, l.id))
            lineas = plan.filtered(lambda l: not l.display_type)
            textos = plan.filtered('display_type').mapped('name') + lineas[:1].mapped('name')
            order.nv_plan = '\n'.join(textos) if lineas else False
            order.nv_plan_pct = lineas[:1].cotizador_pct
            order.nv_plan_pct_texto = formato_porcentaje(order.nv_plan_pct) if lineas else False

    @api.depends('nv_bonificacion_id.porcentaje')
    def _compute_nv_bonificacion_pct_texto(self):
        """Porcentaje de la bonificación, para mostrar (issue #44). Los usuarios externos no ven las bonificaciones."""
        externo = self.env['res.partner']._cotizador_es_externo()
        for order in self:
            bonificacion = order.nv_bonificacion_id
            order.nv_bonificacion_pct_texto = (formato_porcentaje(bonificacion.porcentaje)
                                               if bonificacion and not externo else False)

    def _nv_ajustes_en_orden(self):
        """Ajustes de la operación en el orden de la cascada: los de porcentaje en el orden de la lista y al final
        los de monto fijo (issue #45).

        @return cotizador.nv.ajuste ordenados.
        """
        self.ensure_one()
        ajustes = self.nv_ajuste_ids.sorted('sequence')
        return (ajustes.filtered(lambda a: a.tipo_calculo == 'porcentaje')
                + ajustes.filtered(lambda a: a.tipo_calculo != 'porcentaje'))

    def _nv_cascada_ajustes(self):
        """Primer tramo de la cascada: los ajustes de la operación sobre el precio de lista.

        @return (dict ajuste → importe con signo, monto después de los ajustes).
        """
        self.ensure_one()
        round_ = self.currency_id.round if self.currency_id else (lambda valor: valor)
        monto = self.amount_subtotal_productos
        importes = {}
        for ajuste in self._nv_ajustes_en_orden():
            base = monto * ajuste.porcentaje / 100 if ajuste.tipo_calculo == 'porcentaje' else ajuste.monto
            valor = abs(round_(base))
            importes[ajuste] = -valor if ajuste.tipo == 'descuento' else valor
            monto += importes[ajuste]
        return importes, monto

    def _nv_calculo(self):
        """Cálculo de la Nota de Venta en cascada (ver el encabezado del archivo). No modifica el pedido.

        @return dict con el valor de cada campo de NV_TOTALES.
        """
        self.ensure_one()
        round_ = self.currency_id.round
        lista = self.amount_subtotal_productos
        importes, monto = self._nv_cascada_ajustes()
        plan = round_(monto * self.nv_plan_pct / 100)
        monto += plan
        bonificacion = -round_(monto * self.nv_bonificacion_id.porcentaje / 100)
        neto = monto + bonificacion
        iva_lista = sum(self.order_line.filtered(
            lambda l: not l.display_type and l._is_cotizador_product_line()).mapped('price_tax'))
        iva = round_(iva_lista * neto / lista) if lista else 0.0
        return {
            'nv_precio_lista': lista,
            'nv_importe_ajustes': sum(importes.values()),
            'nv_importe_plan': plan,
            'nv_importe_bonificacion': bonificacion,
            'nv_neto': neto,
            'nv_iva': iva,
            'nv_total': neto + iva,
        }

    @api.depends('amount_subtotal_productos', 'nv_bonificacion_id.porcentaje', 'nv_ajuste_ids.importe',
                 'order_line.price_tax', 'nv_plan_pct')
    def _compute_nv_totales(self):
        """Totales de la Nota de Venta (_nv_calculo()). Los usuarios externos no ven el desglose."""
        externo = self.env['res.partner']._cotizador_es_externo()
        for order in self:
            order.update(dict.fromkeys(NV_TOTALES, 0.0) if externo else order._nv_calculo())

    @api.depends('state', 'nv_monto_cliente', 'amount_subtotal_productos', 'nv_bonificacion_id.porcentaje',
                 'nv_ajuste_ids.importe', 'order_line.price_tax', 'nv_plan_pct')
    def _compute_nv_comision(self):
        """Costo con IVA y Factura de Comisión (issue #46). Con sudo: el concesionario los ve sin ver el desglose."""
        for order in self:
            costo = order.sudo()._nv_calculo()['nv_total'] if order.state == 'sale' else 0.0
            order.nv_costo_con_iva = costo
            order.nv_comision = order.nv_monto_cliente - costo if order.nv_monto_cliente else 0.0

    @api.constrains('nv_monto_cliente', 'nv_bonificacion_id', 'nv_ajuste_ids')
    def _check_nv_comision(self):
        """La Factura de Comisión nunca es negativa (issue #46): no se guarda una Nota de Venta con un monto a
        facturar menor que el costo con IVA. Sin monto cargado no se controla.

        También se llama desde cotizador.nv.ajuste y al cambiar el plan de pago (_cotizador_update_adjustments()).

        @throws ValidationError Si el monto es negativo o la comisión queda negativa.
        """
        for order in self.filtered('nv_monto_cliente'):
            if order.nv_monto_cliente < 0:
                raise ValidationError(_("El Monto a Facturar a Cliente no puede ser negativo."))
            costo = order.sudo()._nv_calculo()['nv_total']
            if order.currency_id.compare_amounts(order.nv_monto_cliente, costo) < 0:
                raise ValidationError(_(
                    "La Factura de Comisión no puede ser negativa: el Monto a Facturar a Cliente (%(monto)s) es "
                    "menor que el Costo Concesionario con IVA (%(costo)s).",
                    monto=order.currency_id.format(order.nv_monto_cliente), costo=order.currency_id.format(costo)))

    def _cotizador_update_adjustments(self):
        """Recalcula los ajustes del pedido; en un pedido confirmado (cambio de plan de pago), controla que la
        comisión no quede negativa (_check_nv_comision()).

        @return Lo que devuelve el método original.
        @throws ValidationError Si la comisión queda negativa.
        """
        res = super()._cotizador_update_adjustments()
        self.filtered(lambda o: o.state == 'sale')._check_nv_comision()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        """Crea pedidos; la Nota de Venta y el anexo se completan recién con el pedido confirmado, así que no
        vienen al crear (los mismos controles que write(): sin ellos, un usuario externo podía crear el pedido con
        la bonificación del concesionario elegida).

        @param vals_list Lista de diccionarios de valores.
        @return Los pedidos creados.
        @throws AccessError Si un usuario externo pone datos de la Nota de Venta.
        @throws UserError Si se pone algún dato de la Nota de Venta o del anexo.
        """
        for vals in vals_list:
            cargados = {campo for campo in CONFIRMED_ONLY_FIELDS & vals.keys() if vals[campo]}
            if NV_FIELDS & cargados and self.env['res.partner']._cotizador_es_externo():
                raise AccessError(_("La Nota de Venta la completa el personal de Crucianelli."))
            if cargados:
                raise UserError(_("La Nota de Venta y el anexo técnico se completan después de confirmar el pedido."))
        return super().create(vals_list)

    def write(self, vals):
        """Escribe; la Nota de Venta y el anexo se completan solo con el pedido confirmado.

        @param vals Valores a escribir.
        @return True.
        @throws AccessError Si un usuario externo escribe los datos de la Nota de Venta.
        @throws UserError Si el pedido no está confirmado.
        """
        if CONFIRMED_ONLY_FIELDS & vals.keys():
            if NV_FIELDS & vals.keys() and self.env['res.partner']._cotizador_es_externo():
                raise AccessError(_("La Nota de Venta la completa el personal de Crucianelli."))
            if any(order.state != 'sale' for order in self):
                raise UserError(_("La Nota de Venta y el anexo técnico se completan después de confirmar el pedido."))
        return super().write(vals)

    def action_confirm(self):
        """Confirma y deja lista la plantilla del anexo técnico de la máquina.

        @return Resultado estándar de la confirmación.
        @throws ValidationError Si un pedido que se vuelve a confirmar queda con la comisión negativa.
        """
        res = super().action_confirm()
        for order in self.filtered(lambda o: o.state == 'sale' and not o.cotizador_anexo_plantilla_id):
            order.cotizador_anexo_plantilla_id = order._get_maquina_template().cotizador_anexo_plantilla_id
        # Un pedido que se vuelve a confirmar conserva el monto a facturar: con los precios de ahora, la comisión
        # tampoco puede quedar negativa
        self.filtered(lambda o: o.state == 'sale')._check_nv_comision()
        return res

    def action_nv_cargar_anexo(self):
        """Botón *Cargar anexo técnico*: toma la plantilla de la máquina del pedido.

        Sirve para los pedidos confirmados antes de que la máquina tuviera plantilla.

        @return True.
        @throws UserError Si el pedido no está confirmado o la máquina no tiene plantilla.
        """
        self.ensure_one()
        plantilla = self._get_maquina_template().cotizador_anexo_plantilla_id
        if self.state != 'sale':
            raise UserError(_("El anexo técnico se completa después de confirmar el pedido."))
        if not plantilla:
            raise UserError(_("La máquina del pedido no tiene una plantilla de anexo técnico. "
                              "Se elige en la ficha de la máquina."))
        self.cotizador_anexo_plantilla_id = plantilla
        return True

    def action_nv_quitar_plan(self):
        """Botón *Quitar plan*: borra el plan de pago del pedido para poder elegir otro.

        @return True.
        """
        self.ensure_one()
        self.order_line.filtered('is_plan_pago').with_context(cotizador_ajustar_confirmada=True).unlink()
        return True

    def _cotizador_anexo_filas(self):
        """Anexo técnico listo para imprimir.

        @return Lista de dicts `{'seccion': bool, 'label': texto, 'valor': texto}` en el orden de la plantilla;
                las filas con `seccion` son los títulos (separadores).
        """
        self.ensure_one()
        filas = []
        for prop in self.read(['anexo_tecnico'])[0]['anexo_tecnico'] or []:
            if prop.get('type') == 'separator':
                filas.append({'seccion': True, 'label': prop.get('string') or '', 'valor': ''})
                continue
            filas.append({'seccion': False, 'label': prop.get('string') or '', 'valor': self._cotizador_anexo_valor(prop)})
        return filas

    @staticmethod
    def _cotizador_anexo_valor(prop):
        """Valor de una pregunta del anexo como texto.

        @param prop Propiedad con su valor (formato de `read()` de un campo de propiedades).
        @return Texto para imprimir ('' si está sin completar).
        """
        valor, tipo = prop.get('value'), prop.get('type')
        if tipo == 'boolean':
            return 'Sí' if valor else 'No'
        if valor in (None, False, ''):
            return ''
        formato = ANEXO_FORMATOS.get(tipo)
        return formato(prop, valor) if formato else str(valor)

    def action_imprimir_nota_venta(self):
        """Botón *Imprimir Nota de Venta*.

        @return Acción del reporte de la Nota de Venta.
        @throws AccessError Si la pide un usuario externo.
        @throws UserError Si el pedido no está confirmado o le falta la condición de pago o la bonificación.
        """
        self.ensure_one()
        if self.env['res.partner']._cotizador_es_externo():
            raise AccessError(_("La Nota de Venta la imprime el personal de Crucianelli."))
        if self.state != 'sale':
            raise UserError(_("La Nota de Venta se imprime después de confirmar el pedido."))
        faltan = [texto for falta, texto in (
            (not self.nv_plan, _("la condición de pago (plan de pago)")),
            (not self.nv_bonificacion_id, _("la bonificación del concesionario")),
        ) if falta]
        if faltan:
            raise UserError(_("Para imprimir la Nota de Venta falta elegir %s.", _(" y ").join(faltan)))
        return self.env.ref('cotizador.action_report_nota_venta').report_action(self)


class SaleOrderLineNotaVenta(models.Model):
    """Línea de pedido: el plan de pago se puede cambiar con el pedido confirmado."""
    _inherit = 'sale.order.line'

    def _check_line_unlink(self):
        """Odoo no deja borrar líneas de un pedido confirmado; las del plan de pago sin facturar, sí.

        La condición de pago de la Nota de Venta se elige (y se puede cambiar) después de confirmar.

        @return Líneas que no se pueden borrar.
        """
        return super()._check_line_unlink().filtered(lambda line: not line.is_plan_pago or line.invoice_lines)

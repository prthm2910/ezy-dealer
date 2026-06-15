# -*- coding: utf-8 -*-
"""
Order line items — individual products or bundles within an order.
Computes subtotal, tax, and total from quantity, price, discount, tax rate.
"""
from odoo import api, fields, models


class EzyDealerOrderLine(models.Model):
    _name = 'ezy.dealer.order.line'
    _description = 'Order Line'
    _inherit = ['ezy.dealer.base', 'ezy.dealer.quantity.mixin']
    _order = 'sequence, id'

    hrid_prefix = 'ODLN'

    order_id = fields.Many2one(
        comodel_name='ezy.dealer.order', string='Order',
        required=True, ondelete='cascade',
    )
    product_id = fields.Many2one(
        comodel_name='ezy.dealer.product', string='Product',
        ondelete='restrict',
    )
    bundle_id = fields.Many2one(
        comodel_name='ezy.dealer.bundle', string='Bundle',
        ondelete='restrict',
    )
    name = fields.Char(
        string='Description', required=True,
        help='Auto-filled from product/bundle name if set.',
    )
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    unit_price = fields.Float(string='Unit Price', required=True)
    discount = fields.Float(string='Discount (%)', default=0.0)
    tax_rate = fields.Float(string='Tax Rate (%)', default=0.0)
    subtotal = fields.Float(
        string='Subtotal', compute='_compute_totals', store=True,
        help='quantity * unit_price * (1 - discount/100).',
    )
    tax_amount = fields.Float(
        string='Tax Amount', compute='_compute_totals', store=True,
        help='subtotal * tax_rate / 100.',
    )
    total = fields.Float(
        string='Total', compute='_compute_totals', store=True,
        help='subtotal + tax_amount.',
    )
    sequence = fields.Integer(string='Sequence', default=10)

    @api.depends('quantity', 'unit_price', 'discount', 'tax_rate')
    def _compute_totals(self):
        for line in self:
            line.subtotal = (
                line.quantity * line.unit_price * (1 - line.discount / 100)
            )
            line.tax_amount = line.subtotal * line.tax_rate / 100
            line.total = line.subtotal + line.tax_amount

    @api.onchange('product_id')
    def _onchange_product_id(self):
        self._fill_from(self.product_id, 'name', 'unit_price')

    @api.onchange('bundle_id')
    def _onchange_bundle_id(self):
        self._fill_from(self.bundle_id, 'name', 'unit_price')

    def _fill_from(self, source, *fields):
        if source:
            for f in fields:
                setattr(self, f, getattr(source, f))

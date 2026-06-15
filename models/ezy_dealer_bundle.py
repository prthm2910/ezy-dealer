# -*- coding: utf-8 -*-
"""
Distributor product bundles — combine catalog products into
a single purchasable item offered to dealers.
"""
from odoo import api, fields, models


class EzyDealerBundle(models.Model):
    _name = 'ezy.dealer.bundle'
    _description = 'Distributor Product Bundle'
    _inherit = ['ezy.dealer.base', 'mail.thread']
    _order = 'name'

    hrid_prefix = 'BNDL'

    name = fields.Char(string='Bundle Name', required=True)
    code = fields.Char(string='Bundle Code', index=True)
    distributor_id = fields.Many2one(
        comodel_name='res.partner', string='Distributor', required=True,
        domain=[('partner_type', '=', 'distributor')],
        ondelete='restrict',
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one(
        comodel_name='res.company', string='Company',
        compute='_compute_company_id', store=True,
        help='Derived from the distributor.',
    )
    bundle_line_ids = fields.One2many(
        comodel_name='ezy.dealer.bundle.line', inverse_name='bundle_id',
        string='Bundle Lines',
    )
    list_price = fields.Float(
        string='Bundle List Price', compute='_compute_prices', store=True,
        help='Sum of all bundle line subtotals.',
    )
    cost_price = fields.Float(
        string='Bundle Cost Price', compute='_compute_prices', store=True,
        help='Sum of all bundle line product costs.',
    )
    margin = fields.Float(
        string='Margin', compute='_compute_prices', store=True,
        help='list_price - cost_price.',
    )
    margin_pct = fields.Float(
        string='Margin (%)', compute='_compute_prices', store=True,
        help='Margin as a percentage of list price.',
    )
    image = fields.Binary(string='Image', attachment=True)

    @api.depends('bundle_line_ids.subtotal',
                 'bundle_line_ids.product_id.cost_price')
    def _compute_prices(self):
        for bundle in self:
            lines = bundle.bundle_line_ids
            list_total = sum(lines.mapped('subtotal'))
            cost_total = sum(
                line.product_id.cost_price * line.quantity
                for line in lines if line.product_id
            )
            bundle.list_price = list_total
            bundle.cost_price = cost_total
            bundle.margin = list_total - cost_total
            bundle.margin_pct = (
                (bundle.margin / list_total * 100) if list_total else 0.0
            )

    @api.depends('distributor_id')
    def _compute_company_id(self):
        for bundle in self:
            bundle.company_id = (
                bundle.distributor_id.company_id if bundle.distributor_id
                else False
            )


class EzyDealerBundleLine(models.Model):
    """A product + quantity within a bundle."""
    _name = 'ezy.dealer.bundle.line'
    _description = 'Bundle Line'
    _inherit = ['ezy.dealer.base', 'ezy.dealer.quantity.mixin']
    _order = 'bundle_id, id'

    hrid_prefix = 'BNDLLINE'

    bundle_id = fields.Many2one(
        comodel_name='ezy.dealer.bundle', string='Bundle',
        required=True, ondelete='cascade',
    )
    product_id = fields.Many2one(
        comodel_name='ezy.dealer.product', string='Product',
        required=True, ondelete='restrict',
    )
    quantity = fields.Float(string='Quantity', default=1.0)
    unit_price = fields.Float(
        string='Unit Price', required=True,
        help='Price of this product within the bundle.',
    )
    subtotal = fields.Float(
        string='Subtotal', compute='_compute_subtotal', store=True,
        help='quantity * unit_price.',
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.list_price

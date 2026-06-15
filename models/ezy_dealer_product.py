# -*- coding: utf-8 -*-
"""
Company product catalog — products are defined here, then stocked
by distributors or bundled for dealer purchase.
"""
from odoo import api, fields, models


class EzyDealerProduct(models.Model):
    _name = 'ezy.dealer.product'
    _description = 'Company Product Catalog'
    _inherit = ['ezy.dealer.base', 'mail.thread', 'mail.activity.mixin']
    _order = 'sequence, name'

    hrid_prefix = 'PROD'

    name = fields.Char(string='Product Name', required=True, index=True)
    default_code = fields.Char(
        string='Internal Reference', index=True,
        help='SKU or internal product code.',
    )
    description = fields.Text(string='Description')
    category_id = fields.Many2one(
        comodel_name='product.category', string='Category',
        ondelete='restrict',
    )
    list_price = fields.Float(
        string='List Price', required=True,
        help='Company selling price to distributors.',
    )
    cost_price = fields.Float(
        string='Cost Price',
        help='Company cost to procure/manufacture.',
    )
    uom_id = fields.Many2one(
        comodel_name='uom.uom', string='Unit of Measure',
        default=lambda self: self.env.ref(
            'uom.product_uom_unit', raise_if_not_found=False,
        ),
    )
    image = fields.Binary(string='Image', attachment=True)
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one(
        comodel_name='res.company', string='Company',
        default=lambda self: self.env.company,
    )
    sequence = fields.Integer(string='Sequence', default=10,
                              help='Sort order in lists.')
    order_line_ids = fields.One2many(
        comodel_name='ezy.dealer.order.line', inverse_name='product_id',
        string='Order Lines', readonly=True,
    )
    order_count = fields.Integer(
        string='Order Count', compute='_compute_order_count',
        help='Number of distinct orders referencing this product.',
    )

    @api.depends('order_line_ids.order_id')
    def _compute_order_count(self):
        """Count distinct orders that include this product."""
        for product in self:
            product.order_count = len(
                product.order_line_ids.mapped('order_id')
            )

    def action_view_orders(self):
        """Open the list of orders containing this product."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Orders with %s' % self.name,
            'res_model': 'ezy.dealer.order',
            'view_mode': 'list,form',
            'domain': [('order_line_ids.product_id', '=', self.id)],
        }

# -*- coding: utf-8 -*-
"""
Extend res.partner with the EzyDealer hierarchy:
    Company → Distributor → Dealer
"""
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    partner_type = fields.Selection(
        selection=[
            ('company', 'Company'),
            ('distributor', 'Distributor'),
            ('dealer', 'Dealer'),
        ],
        string='Partner Type', default='company', required=True,
        help='Role in the EzyDealer hierarchy.',
    )
    parent_partner_id = fields.Many2one(
        comodel_name='res.partner', string='Parent Partner',
        ondelete='restrict',
        help='Parent in the hierarchy: distributor → company, dealer → distributor.',
    )
    child_partner_ids = fields.One2many(
        comodel_name='res.partner', inverse_name='parent_partner_id',
        string='Child Partners',
        help='Direct child partners in the hierarchy.',
    )
    child_partner_count = fields.Integer(
        string='Child Count', compute='_compute_child_partner_count',
        help='Number of direct child partners.',
    )
    commission_rate = fields.Float(
        string='Commission Rate (%)', default=0.0,
        help='Markup/commission percentage for distributors.',
    )
    distributor_id = fields.Many2one(
        comodel_name='res.partner', string='Distributor',
        ondelete='restrict',
        help='For dealers: the supplying distributor.',
    )
    company_id = fields.Many2one(
        comodel_name='res.company', string='Company',
        help='The Odoo company this partner belongs to.',
    )

    @api.depends('child_partner_ids')
    def _compute_child_partner_count(self):
        for partner in self:
            partner.child_partner_count = len(partner.child_partner_ids)

    @api.model_create_multi
    def create(self, vals_list):
        """Auto-link distributor_id for dealers and distributors."""
        for vals in vals_list:
            ptype = vals.get('partner_type')
            if ptype == 'dealer' and vals.get('parent_partner_id'):
                vals['distributor_id'] = vals['parent_partner_id']
            elif ptype == 'distributor' and 'company_id' in vals:
                vals['distributor_id'] = vals['company_id']
        return super().create(vals_list)

# -*- coding: utf-8 -*-
"""
Partner, bundle, and ticket controllers for EzyDealer.
"""
from odoo import http, _
from odoo.http import request

from . import helpers


class EzyDealerPartnerController(http.Controller):

    @http.route(['/my/distributors'], type='http', auth='user', website=True)
    def distributors_list(self, page=1, **kw):
        helpers._require_role('company')
        Partner = request.env['res.partner']
        domain = [(helpers._PARTNER_TYPE, '=', 'distributor')]
        distributors, pager = helpers._paginate(
            Partner, domain, '/my/distributors', page, order='name',
        )
        return request.render('ezy_dealer.ezy_dealer_distributors_list', {
            'distributors': distributors, 'pager': pager,
            'page_title': _('Distributors'),
        })

    @http.route(['/my/bundles'], type='http', auth='user', website=True)
    def bundles(self, **kw):
        helpers._require_role('distributor', 'company')
        partner = helpers._get_current_partner()
        domain = (
            [] if partner.partner_type == 'company'
            else [('distributor_id', '=', partner.id)]
        )
        return request.render('ezy_dealer.ezy_dealer_bundles', {
            'bundles': request.env['ezy.dealer.bundle'].search(domain),
            'page_title': _('My Bundles'),
        })

    @http.route(['/my/dealers'], type='http', auth='user', website=True)
    def dealers(self, **kw):
        helpers._require_role('distributor', 'company')
        partner = helpers._get_current_partner()
        domain = (
            [(helpers._PARTNER_TYPE, '=', 'dealer')]
            if partner.partner_type == 'company'
            else [
                ('parent_partner_id', '=', partner.id),
                (helpers._PARTNER_TYPE, '=', 'dealer'),
            ]
        )
        return request.render('ezy_dealer.ezy_dealer_dealers', {
            'dealers': request.env['res.partner'].search(domain),
            'page_title': _('My Dealers'),
        })

    @http.route(['/my/tickets'], type='http', auth='user', website=True)
    def tickets(self, **kw):
        helpers._require_role('dealer')
        partner = helpers._get_current_partner()
        order_ids = request.env['ezy.dealer.order'].search([
            ('sender_partner_id', '=', partner.id),
        ]).ids
        messages = request.env['mail.message'].search([
            ('model', '=', 'ezy.dealer.order'),
            ('res_id', 'in', order_ids),
            ('author_id', '=', partner.id),
        ], order='create_date desc', limit=20)
        return request.render('ezy_dealer.ezy_dealer_tickets', {
            'partner': partner, 'messages': messages,
            'page_title': _('Support Tickets'),
        })

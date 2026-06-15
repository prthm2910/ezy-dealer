# -*- coding: utf-8 -*-
"""
Dashboard controller for EzyDealer.
"""
from odoo import http, _
from odoo.http import request

from . import helpers


class EzyDealerDashboardController(http.Controller):

    @http.route(['/', '/my'], type='http', auth='user', website=True)
    def root_redirect(self, **kw):
        return request.redirect('/my/dashboard')

    @http.route(['/my/dashboard'], type='http', auth='user', website=True)
    def dashboard(self, **kw):
        partner = helpers._get_current_partner()
        ptype = partner.partner_type

        builder = {
            'distributor': self._get_distributor_dashboard,
            'dealer': self._get_dealer_dashboard,
        }.get(ptype, self._get_admin_dashboard)

        return request.render(
            'ezy_dealer.ezy_dealer_dashboard', builder(partner)
        )

    def _get_distributor_dashboard(self, partner):
        Order = request.env['ezy.dealer.order']
        return {
            'partner': partner,
            'orders': Order.search(
                helpers._my_order_domain(partner),
                limit=10, order='create_date desc',
            ),
            'dealer_orders': Order.search(
                [('receiver_partner_id', '=', partner.id)],
                limit=10, order='create_date desc',
            ),
            'dealer_count': request.env['res.partner'].search_count([
                ('parent_partner_id', '=', partner.id),
                (helpers._PARTNER_TYPE, '=', 'dealer'),
            ]),
            'bundle_count': request.env['ezy.dealer.bundle'].search_count([
                ('distributor_id', '=', partner.id),
            ]),
            'page_title': _('Distributor Dashboard'),
        }

    def _get_dealer_dashboard(self, partner):
        Order = request.env['ezy.dealer.order']
        return {
            'partner': partner,
            'orders': Order.search(
                [('sender_partner_id', '=', partner.id)],
                limit=10, order='create_date desc',
            ),
            'page_title': _('Dealer Dashboard'),
        }

    def _get_admin_dashboard(self, partner):
        Order = request.env['ezy.dealer.order']
        Product = request.env['ezy.dealer.product']
        return {
            'partner': partner,
            'distributor_count': request.env['res.partner'].search_count([
                (helpers._PARTNER_TYPE, '=', 'distributor'),
            ]),
            'dealer_count': request.env['res.partner'].search_count([
                (helpers._PARTNER_TYPE, '=', 'dealer'),
            ]),
            'product_count': Product.search_count([('active', '=', True)]),
            'order_count': Order.search_count([]),
            'orders': Order.search([], limit=10, order='create_date desc'),
            'page_title': _('Platform Overview'),
        }

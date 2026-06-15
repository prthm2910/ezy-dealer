# -*- coding: utf-8 -*-
"""
Order controllers for EzyDealer.
"""
from odoo import http, _
from odoo.exceptions import UserError
from odoo.http import request
import werkzeug.exceptions

from . import helpers


class EzyDealerOrderController(http.Controller):

    @http.route(['/my/orders'], type='http', auth='user', website=True)
    def orders_list(self, page=1, **kw):
        partner = helpers._get_current_partner()
        Order = request.env['ezy.dealer.order']
        orders, pager = helpers._paginate(
            Order, helpers._my_order_domain(partner), '/my/orders', page,
        )
        return request.render('ezy_dealer.ezy_dealer_orders_list', {
            'partner': partner, 'orders': orders,
            'pager': pager, 'page_title': _('My Orders'),
        })

    @http.route(['/my/orders/new'], type='http', auth='user', website=True)
    def order_new(self, **kw):
        partner = helpers._get_current_partner()
        ptype = partner.partner_type

        role_config = {
            'distributor': {
                'order_type': 'distributor_to_company',
                'receiver': request.env['res.partner'].search(
                    [(helpers._PARTNER_TYPE, '=', 'company')], limit=1,
                ),
            },
            'dealer': {
                'order_type': 'dealer_to_distributor',
                'receiver': partner.distributor_id,
            },
            'company': {
                'order_type': 'distributor_to_company',
                'receiver': partner,
            },
        }
        cfg = role_config.get(ptype)
        if not cfg:
            return request.redirect('/web')

        receiver = cfg['receiver']
        bundles = request.env['ezy.dealer.bundle'].search([
            ('active', '=', True),
            ('distributor_id', '=', receiver.id if receiver else False),
        ], order='name')

        return request.render('ezy_dealer.ezy_dealer_order_form', {
            'order': None,
            'products': request.env['ezy.dealer.product'].search(
                [('active', '=', True)], order='name',
            ),
            'bundles': bundles,
            'receiver': receiver,
            'order_type': cfg['order_type'],
            'page_title': _('New Order'),
        })

    @http.route(['/my/orders/submit'], type='http', auth='user',
                website=True, methods=['POST'])
    def order_submit(self, **kw):
        partner = helpers._get_current_partner()
        Order = request.env['ezy.dealer.order']
        OrderLine = request.env['ezy.dealer.order.line']

        order = Order.create({
            'order_type': kw.get('order_type', 'dealer_to_distributor'),
            'sender_partner_id': partner.id,
            'receiver_partner_id': int(kw.get('receiver_id')),
            'notes': kw.get('notes', ''),
            'date_required': kw.get('date_required'),
        })

        line_vals = self._parse_order_lines(kw, order.id)
        if line_vals:
            OrderLine.create(line_vals)

        order.action_submit()
        return request.redirect('/my/orders?submitted=1')

    @staticmethod
    def _parse_order_lines(kw, order_id):
        results = []
        i = 0
        while True:
            qty_key = f'quantity_{i}'
            if qty_key not in kw:
                break
            qty = float(kw.get(qty_key, 0) or 0)
            if qty > 0:
                name = kw.get(f'name_{i}', '').strip()
                unit_price = 0.0
                product_id = kw.get(f'product_id_{i}')
                bundle_id = kw.get(f'bundle_id_{i}')

                if product_id and product_id != '0':
                    prod = request.env['ezy.dealer.product'].browse(
                        int(product_id)
                    )
                    unit_price = prod.list_price
                    if not name:
                        name = prod.name
                elif bundle_id and bundle_id != '0':
                    bundle = request.env['ezy.dealer.bundle'].browse(
                        int(bundle_id)
                    )
                    unit_price = bundle.list_price
                    if not name:
                        name = bundle.name

                line = {
                    'order_id': order_id,
                    'name': name,
                    'quantity': qty,
                    'unit_price': unit_price,
                }
                if product_id and product_id != '0':
                    line['product_id'] = int(product_id)
                if bundle_id and bundle_id != '0':
                    line['bundle_id'] = int(bundle_id)
                results.append(line)
            i += 1

        product_ids = [
            l.get('product_id') for l in results if l.get('product_id')
        ]
        bundle_ids = [
            l.get('bundle_id') for l in results if l.get('bundle_id')
        ]
        if len(product_ids) != len(set(product_ids)):
            raise UserError(
                _('Duplicate products are not allowed in the same order.')
            )
        if len(bundle_ids) != len(set(bundle_ids)):
            raise UserError(
                _('Duplicate bundles are not allowed in the same order.')
            )

        return results

    @http.route(['/my/orders/<int:order_id>'], type='http',
                auth='user', website=True)
    def order_detail(self, order_id, **kw):
        order, partner = helpers._check_order_access(order_id)
        if isinstance(order, werkzeug.exceptions.HTTPException):
            raise order

        is_sender = order.sender_partner_id.id == partner.id
        is_receiver = order.receiver_partner_id.id == partner.id
        state = order.state

        return request.render('ezy_dealer.ezy_dealer_order_detail', {
            'order': order,
            'page_title': _('Order Detail'),
            'can_submit': is_sender and state == 'draft',
            'can_approve': is_receiver and state == 'submitted',
            'can_reject': is_receiver and state == 'submitted',
            'can_ship': is_receiver and state == 'approved',
            'can_deliver': is_sender and state == 'shipped',
            'can_cancel': is_sender and state in ('draft', 'submitted'),
        })

    @http.route(['/my/orders/submit_order'], type='http', auth='user',
                website=True, methods=['POST'])
    def submit_order(self, **kw):
        return self._handle_order_action('submit_order')

    @http.route(['/my/orders/approve'], type='http', auth='user',
                website=True, methods=['POST'])
    def approve_order(self, **kw):
        return self._handle_order_action('approve')

    @http.route(['/my/orders/reject'], type='http', auth='user',
                website=True, methods=['POST'])
    def reject_order(self, **kw):
        return self._handle_order_action('reject')

    @http.route(['/my/orders/ship'], type='http', auth='user',
                website=True, methods=['POST'])
    def ship_order(self, **kw):
        return self._handle_order_action('ship')

    @http.route(['/my/orders/deliver'], type='http', auth='user',
                website=True, methods=['POST'])
    def deliver_order(self, **kw):
        return self._handle_order_action('deliver')

    @http.route(['/my/orders/cancel_order'], type='http', auth='user',
                website=True, methods=['POST'])
    def cancel_order(self, **kw):
        return self._handle_order_action('cancel_order')

    def _handle_order_action(self, action_name):
        result = helpers._order_action(action_name)
        if isinstance(result, werkzeug.wrappers.Response):
            return result

        order, config = result
        getattr(order, config['method'])()
        return request.redirect(
            f'/my/orders/{order.id}?action={config["redirect"]}'
        )

# -*- coding: utf-8 -*-
"""
Shared helpers for EzyDealer website controllers.
"""
import math
import logging

from odoo import http, _
from odoo.http import request
import werkzeug.exceptions


_logger = logging.getLogger(__name__)

_PARTNER_TYPE = 'partner_type'


def _require_role(*roles):
    partner = request.env.user.partner_id
    if partner.partner_type not in roles:
        raise werkzeug.exceptions.Forbidden(_('Access Denied'))
    return partner


def _get_current_partner():
    return request.env.user.partner_id


def _pager(url, total, page=1, step=10):
    page = int(page) if str(page).isdigit() else 1
    page_count = max(1, math.ceil(total / step))
    page = max(1, min(page, page_count))
    return {
        'page_count': page_count,
        'page': page,
        'page_first': 1,
        'page_last': page_count,
        'page_prev': page - 1 if page > 1 else None,
        'page_next': page + 1 if page < page_count else None,
        'url': url,
    }


def _paginate(model, domain, url, page=1, order='create_date desc', limit=10):
    total = model.search_count(domain)
    pager = _pager(url, total, page, limit)
    records = model.search(
        domain,
        offset=(pager['page'] - 1) * limit,
        limit=limit,
        order=order,
    )
    return records, pager


def _my_order_domain(partner):
    if partner.partner_type == 'company':
        return []
    if partner.partner_type == 'distributor':
        return [
            '|',
            ('sender_partner_id', '=', partner.id),
            ('receiver_partner_id', '=', partner.id),
        ]
    return [('sender_partner_id', '=', partner.id)]


def _invoice_domain(partner):
    if partner.partner_type == 'company':
        return []
    Order = request.env['ezy.dealer.order']
    order_ids = Order.sudo().search(_my_order_domain(partner)).ids
    if not order_ids:
        return [('partner_id', '=', partner.id)]
    invoice_ids = Order.sudo().browse(order_ids).mapped('invoice_ids').ids
    if not invoice_ids:
        return [('partner_id', '=', partner.id)]
    return [('id', 'in', invoice_ids)]


def _check_order_access(order_id):
    order = request.env['ezy.dealer.order'].browse(order_id)
    if not order.exists():
        raise werkzeug.exceptions.NotFound(_('Order not found.'))
    partner = _get_current_partner()
    if partner.partner_type != 'company':
        if not order.is_sender and not order.is_receiver:
            raise werkzeug.exceptions.Forbidden(_('Access Denied'))
    return order, partner


_ORDER_ACTIONS = {
    'submit_order': {
        'method': 'action_submit', 'role': 'sender',
        'states': ('draft',), 'redirect': 'submitted',
    },
    'approve': {
        'method': 'action_approve', 'role': 'receiver',
        'states': ('submitted',), 'redirect': 'approved',
    },
    'reject': {
        'method': 'action_reject', 'role': 'receiver',
        'states': ('submitted',), 'redirect': 'rejected',
    },
    'ship': {
        'method': 'action_ship', 'role': 'receiver',
        'states': ('approved',), 'redirect': 'shipped',
    },
    'deliver': {
        'method': 'action_deliver', 'role': 'sender',
        'states': ('shipped',), 'redirect': 'delivered',
    },
    'cancel_order': {
        'method': 'action_cancel', 'role': 'sender',
        'states': ('draft', 'submitted'), 'redirect': 'cancelled',
    },
}


def _order_action(action_name):
    order_id = int(http.request.params.get('order_id', 0))
    if not order_id:
        return request.redirect('/my/orders')

    config = _ORDER_ACTIONS.get(action_name)
    if not config:
        _logger.error('Unknown order action: %s', action_name)
        return request.redirect('/my/orders')

    order, partner = _check_order_access(order_id)
    if isinstance(order, werkzeug.exceptions.HTTPException):
        return request.redirect('/my/orders')

    role_check = getattr(
        order, 'is_sender' if config['role'] == 'sender' else 'is_receiver'
    )
    if not role_check:
        raise werkzeug.exceptions.Forbidden(
            _('You cannot perform this action on this order.')
        )

    if order.state not in config['states']:
        raise werkzeug.exceptions.Forbidden(
            _('This action is not available in the current order state.')
        )

    return order, config

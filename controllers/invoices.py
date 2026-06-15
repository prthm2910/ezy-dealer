# -*- coding: utf-8 -*-
"""
Invoice controllers for EzyDealer.
"""
from odoo import http, _
from odoo.http import request
import werkzeug.exceptions

from . import helpers


class EzyDealerInvoiceController(http.Controller):

    @http.route(['/my/invoices'], type='http', auth='user', website=True)
    def invoices_list(self, page=1, **kw):
        partner = helpers._get_current_partner()
        Invoice = request.env['account.move']
        domain = helpers._invoice_domain(partner)
        domain += [('move_type', 'in', ['out_invoice', 'out_refund'])]
        invoices, pager = helpers._paginate(
            Invoice.sudo(), domain, '/my/invoices', page,
            order='create_date desc',
        )
        return request.render('ezy_dealer.ezy_dealer_invoices_list', {
            'partner': partner, 'invoices': invoices,
            'pager': pager, 'page_title': _('My Invoices'),
        })

    @http.route(['/my/invoices/<int:invoice_id>'], type='http',
                auth='user', website=True)
    def invoice_detail(self, invoice_id, **kw):
        partner = helpers._get_current_partner()
        Invoice = request.env['account.move']
        domain = helpers._invoice_domain(partner)
        domain += [('id', '=', invoice_id)]
        invoice = Invoice.sudo().search(domain, limit=1)
        if not invoice:
            raise werkzeug.exceptions.NotFound(_('Invoice not found.'))
        can_pay = (
            partner.id == invoice.partner_id.id
            and invoice.payment_state == 'not_paid'
        )
        return request.render('ezy_dealer.ezy_dealer_invoice_detail', {
            'invoice': invoice,
            'can_pay': can_pay,
            'page_title': _('Invoice Detail'),
        })

    @http.route(['/my/invoices/<int:invoice_id>/pay'], type='http',
                auth='user', website=True, methods=['POST'])
    def invoice_pay(self, invoice_id, **kw):
        partner = helpers._get_current_partner()
        Invoice = request.env['account.move']
        domain = helpers._invoice_domain(partner)
        domain += [('id', '=', invoice_id)]
        invoice = Invoice.sudo().search(domain, limit=1)
        if not invoice:
            return request.redirect('/my/invoices')
        if invoice.partner_id.id != partner.id:
            return request.redirect(f'/my/invoices/{invoice_id}')
        if invoice.payment_state == 'paid':
            return request.redirect(f'/my/invoices/{invoice_id}')
        if invoice.ref:
            Order = request.env['ezy.dealer.order']
            order = Order.sudo().search(
                [('hrid', '=', invoice.ref)], limit=1
            )
            if order:
                order.action_mark_paid()
        return request.redirect(f'/my/invoices/{invoice_id}?action=paid')

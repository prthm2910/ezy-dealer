# -*- coding: utf-8 -*-
"""
Invoice and payment service for EzyDealer orders.

Keeps accounting concerns (account.move, account.payment, account.journal,
reconciliation) out of the domain model, respecting SRP and DIP.
"""
from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.translate import _


class EzyDealerInvoiceService(models.AbstractModel):
    _name = 'ezy.dealer.invoice.service'
    _description = 'Invoice and Payment Service'

    def create_invoice(self, order):
        """Create and post an account.move for *order* (idempotent).

        Uses ``sudo()`` because non-accounting users (distributors, dealers)
        trigger invoice creation on approval but should not need direct access
        to journal items.

        The invoice's ``partner_id`` is set to the **sender** so that the
        issuing party can see invoices they have created under the standard
        ``partner_id`` record rule. The order HRID is stored in ``ref``.
        """
        order.ensure_one()
        if order.invoice_ids:
            return

        line_vals = [
            (0, 0, {
                'name': line.name,
                'quantity': line.quantity,
                'price_unit': line.unit_price,
            })
            for line in order.order_line_ids
        ]

        AccountMove = self.env['account.move'].sudo()
        invoice = AccountMove.create({
            'move_type': 'out_invoice',
            'partner_id': order.sender_partner_id.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': line_vals,
            'ref': order.hrid,
        })
        invoice.action_post()

        order.invoice_ids = [(4, invoice.id)]

    def mark_paid(self, order):
        """Mark all invoices for *order* as paid.

        Creates a simple payment record for each unpaid invoice and
        reconciles it with the receivable lines.
        """
        BankJournal = self.env['account.journal'].sudo().search([
            ('type', 'in', ('bank', 'cash')),
        ], limit=1)
        if not BankJournal:
            raise UserError(
                _("No bank or cash journal found. "
                  "Please create one to record payments.")
            )

        for invoice in order.invoice_ids:
            if invoice.payment_state == 'paid':
                continue
            payment = self.env['account.payment'].sudo().create({
                'journal_id': BankJournal.id,
                'payment_type': 'inbound',
                'partner_id': invoice.partner_id.id,
                'amount': invoice.amount_total,
                'currency_id': invoice.currency_id.id,
                'date': fields.Date.today(),
            })
            payment.action_post()
            move_lines = payment.move_id.line_ids.filtered(
                lambda l: l.account_id.account_type in (
                    'asset_receivable', 'liability_payable')
            )
            invoice_lines = invoice.line_ids.filtered(
                lambda l: l.account_id.account_type in (
                    'asset_receivable', 'liability_payable')
            )
            (move_lines + invoice_lines).reconcile()

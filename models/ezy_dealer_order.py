# -*- coding: utf-8 -*-
"""
Order model with a finite state machine, role-based guards, and invoice creation.

State flow:
    draft -> submitted -> approved -> shipped -> delivered
                        -> rejected (terminal)
                        -> cancelled (terminal)
"""
from odoo import api, fields, models
from odoo.exceptions import UserError


class _OrderState:
    """Constants for ezy.dealer.order states."""
    DRAFT = 'draft'
    SUBMITTED = 'submitted'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    SHIPPED = 'shipped'
    DELIVERED = 'delivered'
    CANCELLED = 'cancelled'

    # Transitions keyed by current state: list of (target, who_may_transition)
    # who_may_transition is a callable name resolved at runtime.
    VALID_TRANSITIONS = {
        DRAFT: [('submitted', 'is_sender'), ('cancelled', 'is_sender')],
        SUBMITTED: [('approved', 'is_receiver'), ('rejected', 'is_receiver'),
                     ('cancelled', 'is_sender')],
        APPROVED: [('shipped', 'is_receiver'), ('rejected', 'is_receiver')],
        REJECTED: [],
        SHIPPED: [('delivered', 'is_sender')],
        DELIVERED: [],
        CANCELLED: [],  # terminal
    }

    TERMINAL_STATES = {DELIVERED, CANCELLED, REJECTED}

    # States considered "positive outcomes" for UI decoration.
    SUCCESS_STATES = {APPROVED, SHIPPED, DELIVERED}
    DANGER_STATES = {REJECTED, CANCELLED}
    INFO_STATES = {SUBMITTED}


_STATE_LABELS = {
    _OrderState.DRAFT: 'Draft',
    _OrderState.SUBMITTED: 'Submitted',
    _OrderState.APPROVED: 'Approved',
    _OrderState.REJECTED: 'Rejected',
    _OrderState.SHIPPED: 'Shipped',
    _OrderState.DELIVERED: 'Delivered',
    _OrderState.CANCELLED: 'Cancelled',
}


class EzyDealerOrder(models.Model):
    _name = 'ezy.dealer.order'
    _description = 'Purchase Order'
    _inherit = ['ezy.dealer.base', 'mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    hrid_prefix = 'ORD'

    # -- Identification --------------------------------------------------
    name = fields.Char(
        string='Order Reference', required=True, readonly=True,
        copy=False, index=True, default='New',
    )
    order_type = fields.Selection(
        selection=[
            ('distributor_to_company', 'Distributor to Company'),
            ('dealer_to_distributor', 'Dealer to Distributor'),
        ],
        string='Order Type', required=True, default='distributor_to_company',
    )

    # -- State -----------------------------------------------------------
    state = fields.Selection(
        selection=[(k, v) for k, v in _STATE_LABELS.items()],
        string='Status', default=_OrderState.DRAFT, required=True,
        tracking=True, index=True,
    )

    # -- Parties ---------------------------------------------------------
    sender_partner_id = fields.Many2one(
        comodel_name='res.partner', string='Ordered By', required=True,
        help='The partner placing this order (distributor or dealer).',
    )
    receiver_partner_id = fields.Many2one(
        comodel_name='res.partner', string='Ordered From', required=True,
        help='The partner receiving this order (company or distributor).',
    )

    # -- Lines & amounts -------------------------------------------------
    order_line_ids = fields.One2many(
        comodel_name='ezy.dealer.order.line', inverse_name='order_id',
        string='Order Lines', copy=True,
    )
    amount_untaxed = fields.Float(
        string='Untaxed Amount', compute='_compute_amounts', store=True,
    )
    amount_tax = fields.Float(
        string='Tax Amount', compute='_compute_amounts', store=True,
    )
    amount_total = fields.Float(
        string='Total Amount', compute='_compute_amounts', store=True,
    )

    # -- Dates -----------------------------------------------------------
    date_order = fields.Datetime(
        string='Order Date', default=fields.Datetime.now, required=True,
    )
    date_required = fields.Date(string='Required By')
    date_approved = fields.Date(string='Approved On', readonly=True)
    date_delivered = fields.Date(string='Delivered On', readonly=True)

    # -- Misc ------------------------------------------------------------
    notes = fields.Text(string='Notes')
    company_id = fields.Many2one(
        comodel_name='res.company', string='Company',
        default=lambda self: self.env.company,
    )
    invoice_ids = fields.Many2many(
        comodel_name='account.move', string='Invoices', copy=False,
    )
    invoice_count = fields.Integer(
        string='Invoice Count', compute='_compute_invoice_count',
    )

    # -- Computed fields -------------------------------------------------

    @api.depends('order_line_ids.subtotal', 'order_line_ids.tax_amount',
                 'order_line_ids.total')
    def _compute_amounts(self):
        for order in self:
            lines = order.order_line_ids
            order.amount_untaxed = sum(lines.mapped('subtotal'))
            order.amount_tax = sum(lines.mapped('tax_amount'))
            order.amount_total = sum(lines.mapped('total'))

    def _compute_invoice_count(self):
        for order in self:
            order.invoice_count = len(order.invoice_ids)

    # -- Write guard -----------------------------------------------------

    def _skip_terminal_guard(self):
        """Return True if the terminal-state write guard should be bypassed.

        Subclasses can override this to add bypass conditions.
        """
        return self.env.context.get('noupdate') or self.env.context.get(
            'install_mode')

    def write(self, vals):
        """Block any state change on terminal-state orders (UI-safe only).

        Bypassed during module data loading (noupdate/install_mode context)
        so demo data can be loaded/updated without triggering the guard.
        """
        if 'state' in vals and not self._skip_terminal_guard():
            terminal = self.filtered(
                lambda o: o.state in _OrderState.TERMINAL_STATES
            )
            if terminal:
                raise UserError(
                    "Orders in a terminal state cannot be modified. "
                    "Order(s): %s" % ', '.join(terminal.mapped('name'))
                )
        return super().write(vals)

    # -- Role helpers (used by state machine & controllers) --------------

    @property
    def is_sender(self):
        return self.ensure_one().sender_partner_id == self.env.user.partner_id

    @property
    def is_receiver(self):
        return self.ensure_one().receiver_partner_id == self.env.user.partner_id

    # -- Public actions (called from UI buttons) -------------------------

    def action_submit(self):
        self._transitions_to(_OrderState.SUBMITTED)

    def action_approve(self):
        for order in self:
            order._transitions_to(_OrderState.APPROVED)
            self.env['ezy.dealer.invoice.service'].create_invoice(order)
            order.date_approved = fields.Date.today()

    def action_reject(self):
        self._transitions_to(_OrderState.REJECTED)

    def action_ship(self):
        self._transitions_to(_OrderState.SHIPPED)

    def action_deliver(self):
        for order in self:
            order._transitions_to(_OrderState.DELIVERED)
            order.date_delivered = fields.Date.today()

    def action_cancel(self):
        for order in self:
            if order.state == _OrderState.CANCELLED:
                continue
            order._transitions_to(_OrderState.CANCELLED)

    # -- Core state machine ----------------------------------------------

    def _transitions_to(self, target_state):
        """
        Transition a single order to *target_state* after validating
        the current state and the caller's role.

        Raises UserError if the transition is illegal.
        """
        self.ensure_one()
        order = self
        transitions = _OrderState.VALID_TRANSITIONS.get(order.state, [])

        # Check if this target is a legal transition from the current state.
        allowed = [t for t in transitions if t[0] == target_state]
        if not allowed:
            raise UserError(
                f"Cannot transition from '{order.state}' to '{target_state}'."
            )

        # Check role permission.
        role_key = allowed[0][1]
        role_check = getattr(order, role_key, lambda: False)
        if not role_check:
            role_label = 'sender' if role_key == 'is_sender' else 'receiver'
            raise UserError(
                f"Only the {role_label} can perform this action."
            )

        order.state = target_state

    # -- Smart button ----------------------------------------------------

    def action_view_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.invoice_ids.ids)],
            'context': {'default_move_type': 'out_invoice'},
        }

    def action_mark_paid(self):
        self.env['ezy.dealer.invoice.service'].mark_paid(self)

# -*- coding: utf-8 -*-
"""
Base audit mixin for all EzyDealer models.

Provides:
- uuid: globally unique row identifier (auto-generated)
- hrid: human-readable ID like ORD-123456 (auto-generated via ir.sequence)
- created_by / updated_by: audit trail of who touched the record

Note: create_date and write_date are inherited from Odoo automatically
and are NOT redeclared here.

Usage::

    class MyModel(models.Model):
        _name = 'ezy.dealer.mymodel'
        _inherit = ['ezy.dealer.base']
        hrid_prefix = 'XYZ'  # required for HRID generation
"""
import uuid

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.translate import _


class EzyDealerBase(models.AbstractModel):
    _name = 'ezy.dealer.base'
    _description = 'Base Audit Model for EzyDealer'

    uuid = fields.Char(
        string='UUID', default=lambda self: str(uuid.uuid4()),
        readonly=True, copy=False, index=True,
        help='Unique identifier for this record.',
    )
    hrid = fields.Char(
        string='HRID', readonly=True, copy=False, index=True,
        help='Human-readable ID (e.g., ORD-000123).',
    )
    created_by = fields.Many2one(
        comodel_name='res.users', string='Created By',
        default=lambda self: self.env.user, readonly=True,
        help='User who created this record.',
    )
    updated_by = fields.Many2one(
        comodel_name='res.users', string='Updated By',
        default=lambda self: self.env.user,
        help='User who last updated this record.',
    )

    # Subclasses MUST override this, e.g. hrid_prefix = 'ORD'.
    hrid_prefix = None

    def _get_hrid_sequence_code(self):
        """Return the ir.sequence code for this model's HRID."""
        prefix = getattr(self, 'hrid_prefix', None)
        if prefix:
            return f'ezy.dealer.{prefix.lower()}'
        return 'ezy.dealer.base'

    def _generate_hrid(self):
        """Generate an HRID using the ir.sequence for this model."""
        sequence_code = self._get_hrid_sequence_code()
        return self.env['ir.sequence'].next_by_code(sequence_code)

    # ------------------------------------------------------------------
    # Create / write overrides
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        """Auto-fill hrid, uuid, created_by, updated_by."""
        uid = self.env.uid
        for vals in vals_list:
            if 'hrid' not in vals or not vals['hrid']:
                hrid = self._generate_hrid()
                if hrid:
                    vals['hrid'] = hrid
            if 'uuid' not in vals or not vals['uuid']:
                vals['uuid'] = str(uuid.uuid4())
            if 'created_by' not in vals:
                vals['created_by'] = uid
            if 'updated_by' not in vals:
                vals['updated_by'] = uid
        return super().create(vals_list)

    def write(self, vals):
        """Auto-update updated_by on every write."""
        if 'updated_by' not in vals:
            vals['updated_by'] = self.env.uid
        return super().write(vals)


class EzyDealerQuantityMixin(models.AbstractModel):
    _name = 'ezy.dealer.quantity.mixin'
    _description = 'Quantity Validation Mixin'

    @api.constrains('quantity')
    def _check_quantity_positive(self):
        for line in self:
            if line.quantity <= 0:
                raise ValidationError(_('Quantity must be greater than zero.'))

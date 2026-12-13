# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class SourceEntry(models.Model):
    """A financial fact that names its source.

    Dashboard totals include a row only when ``verified`` is set, and only
    finance can set that flag. This is the MVP stand-in for a statutory
    ledger until the owner confirms the accounting localisation and the
    upstream systems.
    """

    _name = 'nexora.source.entry'
    _description = 'Verified source entry'
    _inherit = ['mail.thread', 'nexora.security.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True)
    project_id = fields.Many2one(
        'project.project', required=True, index=True, ondelete='restrict',
        check_company=True,
    )
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    entry_type = fields.Selection(
        [('revenue', 'Revenue'), ('cost', 'Cost')],
        required=True, default='cost',
    )
    amount = fields.Monetary(required=True)
    date = fields.Date(default=fields.Date.context_today, required=True)
    source_kind = fields.Selection(
        [
            ('invoice', 'Customer invoice'),
            ('bill', 'Vendor bill'),
            ('bank', 'Bank statement'),
            ('import', 'Controlled import'),
            ('manual', 'Manual entry'),
        ],
        required=True, default='manual',
    )
    source_ref = fields.Char(
        string='Source reference',
        help='Identifier in the system that owns this fact, for example an invoice number.',
    )
    verified = fields.Boolean(tracking=True)
    verified_by_id = fields.Many2one('res.users', readonly=True)
    verified_date = fields.Datetime(readonly=True)
    note = fields.Text()

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id and self.project_id.company_id:
            self.company_id = self.project_id.company_id

    @api.constrains('amount')
    def _check_amount(self):
        for entry in self:
            if entry.amount < 0:
                raise ValidationError(_("Source amounts cannot be negative. Record the direction with the entry type."))

    @api.constrains('project_id', 'company_id')
    def _check_company(self):
        for entry in self:
            if entry.project_id.company_id and entry.project_id.company_id != entry.company_id:
                raise ValidationError(_("The source entry and its project must belong to the same legal entity."))

    def _check_can_verify(self):
        user = self.env.user
        if user.has_group('nexora_capital.group_ai'):
            raise AccessError(_("The Nexora agent user cannot verify source data."))
        if not (
            user.has_group('nexora_capital.group_finance')
            or user.has_group('nexora_capital.group_admin')
            or self.env.su
        ):
            raise UserError(_("Only finance can mark a source entry as verified."))

    @api.model_create_multi
    def create(self, vals_list):
        self._nexora_block_ai()
        for vals in vals_list:
            if vals.get('verified'):
                self._check_can_verify()
                vals['verified_by_id'] = self.env.user.id
                vals['verified_date'] = fields.Datetime.now()
        return super().create(vals_list)

    def write(self, vals):
        self._nexora_block_ai()
        if vals.get('verified'):
            self._check_can_verify()
            vals = dict(vals)
            vals['verified_by_id'] = self.env.user.id
            vals['verified_date'] = fields.Datetime.now()
        if 'verified' in vals and not vals.get('verified'):
            if not self.env.su:
                self._check_can_verify()
            vals = dict(vals)
            vals['verified_by_id'] = False
            vals['verified_date'] = False
        return super().write(vals)

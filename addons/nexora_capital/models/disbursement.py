# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class Disbursement(models.Model):
    _name = 'nexora.disbursement'
    _description = 'Capital disbursement record'
    _inherit = ['mail.thread', 'nexora.security.mixin']
    _order = 'id desc'

    name = fields.Char(required=True, copy=False, default='New', readonly=True)
    request_id = fields.Many2one(
        'nexora.capital.request', required=True, ondelete='restrict', index=True,
    )
    company_id = fields.Many2one(related='request_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='request_id.currency_id')
    amount = fields.Monetary(required=True)
    disbursement_date = fields.Date(default=fields.Date.context_today, required=True)
    state = fields.Selection(
        [
            ('recorded', 'Recorded'),
            ('reconciled', 'Reconciled'),
            ('variance', 'Variance'),
        ],
        default='recorded', required=True, tracking=True, index=True,
    )
    source_ref = fields.Char(string='Authoritative source reference')
    source_amount = fields.Monetary(
        string='Amount on the source',
        help='Amount reported by the authoritative source during reconciliation.',
    )
    variance_amount = fields.Monetary(compute='_compute_variance', store=True)
    recorded_by_id = fields.Many2one('res.users', readonly=True)
    note = fields.Text()

    _request_unique = models.Constraint(
        'UNIQUE(request_id)',
        'Each capital request can have only one disbursement record.',
    )

    @api.depends('amount', 'source_amount', 'state')
    def _compute_variance(self):
        for row in self:
            if row.state == 'recorded' or not row.source_ref:
                row.variance_amount = 0.0
            else:
                row.variance_amount = (row.source_amount or 0.0) - row.amount

    @api.model_create_multi
    def create(self, vals_list):
        self._nexora_block_ai()
        if not self.env.su and not self.env.user.has_group('nexora_capital.group_finance'):
            raise AccessError(_("Only finance can record a disbursement."))
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('nexora.disbursement') or 'New'
            vals.setdefault('recorded_by_id', self.env.user.id)
        return super().create(vals_list)

    def write(self, vals):
        self._nexora_block_ai()
        if 'state' in vals and not self.env.su:
            raise UserError(_("Disbursement status changes only through reconciliation."))
        if not self.env.su and not self.env.user.has_group('nexora_capital.group_finance'):
            raise AccessError(_("Only finance can update a disbursement record."))
        return super().write(vals)

    def action_reconcile(self):
        """Compare the recorded amount with the authoritative source."""
        for row in self:
            row._nexora_block_ai()
            actor = self.env.user
            if not actor.has_group('nexora_capital.group_finance'):
                raise AccessError(_("Only finance can reconcile a disbursement."))
            if actor.has_group('nexora_capital.group_ai'):
                raise AccessError(_("The Nexora agent user cannot reconcile a disbursement."))
            if row.state != 'recorded':
                raise UserError(_("Only a recorded disbursement can be reconciled."))
            if not row.source_ref:
                raise UserError(_("A source reference is required before reconciliation."))
            if not row.source_amount:
                raise UserError(_("The amount on the authoritative source is missing."))
            matched = abs(row.source_amount - row.amount) < 0.0001
            new_state = 'reconciled' if matched else 'variance'
            row.sudo().write({'state': new_state})
            request = row.request_id
            if matched and request.state == 'disbursed':
                request.sudo().with_context(tracking_disable=True).write({'state': 'reconciled'})
            detail = _(
                "%(user)s reconciled %(name)s against %(source)s. Source amount %(source_amount).2f, recorded %(amount).2f.",
                user=actor.name,
                name=row.name,
                source=row.source_ref,
                source_amount=row.source_amount,
                amount=row.amount,
            )
            request._audit('reconcile', detail, actor=actor)
        return True

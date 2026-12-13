# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError


class AIProposal(models.Model):
    """A recommendation drafted for a person to read.

    States are draft, reviewed and archived. None of them approve capital,
    move money, or record a disbursement.
    """

    _name = 'nexora.ai.proposal'
    _description = 'AI draft proposal'
    _inherit = ['mail.thread']
    _order = 'id desc'

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    author_id = fields.Many2one(
        'res.users', required=True, default=lambda self: self.env.user, readonly=True,
    )
    question = fields.Text(string='Question asked')
    body = fields.Text(required=True, string='Draft recommendation')
    project_id = fields.Many2one('project.project', check_company=True, index=True)
    capital_request_id = fields.Many2one('nexora.capital.request', check_company=True, index=True)
    idempotency_key = fields.Char(index=True, copy=False)
    state = fields.Selection(
        [('draft', 'Draft'), ('reviewed', 'Reviewed'), ('archived', 'Archived')],
        default='draft', required=True, tracking=True, index=True,
    )
    evidence_note = fields.Char(
        help='Short note on which permitted records the draft was based on.',
    )

    _idempotency_company_uniq = models.Constraint(
        'UNIQUE(company_id, idempotency_key)',
        'A draft proposal with this idempotency key already exists for this legal entity.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # A proposal is always born as a draft, whatever the caller sends.
            vals['state'] = 'draft'
            if vals.get('idempotency_key') == '':
                vals['idempotency_key'] = False
            vals.setdefault('author_id', self.env.user.id)
            vals.setdefault('company_id', self.env.company.id)
            key = vals.get('idempotency_key')
            if key:
                existing = self.sudo().search([
                    ('idempotency_key', '=', key),
                    ('company_id', '=', vals['company_id']),
                ], limit=1)
                if existing:
                    raise UserError(_(
                        "A draft proposal with idempotency key %(key)s already exists (%(name)s).",
                        key=key,
                        name=existing.display_name,
                    ))
        records = super().create(vals_list)
        for rec in records:
            rec._audit_proposal()
        return records

    def write(self, vals):
        if self.env.user.has_group('nexora_capital.group_ai') and not self.env.su:
            raise AccessError(_("The agent user cannot modify a proposal after creating the draft."))
        if 'state' in vals and vals['state'] not in ('draft', 'reviewed', 'archived'):
            raise UserError(_("A proposal cannot take a capital-approval state."))
        return super().write(vals)

    def action_mark_reviewed(self):
        self._check_human_reviewer()
        self.write({'state': 'reviewed'})
        return True

    def action_archive_proposal(self):
        self._check_human_reviewer()
        self.write({'state': 'archived'})
        return True

    def _check_human_reviewer(self):
        user = self.env.user
        if user.has_group('nexora_capital.group_ai'):
            raise AccessError(_("The agent user cannot review or archive a proposal."))
        if not (
            user.has_group('nexora_capital.group_approver')
            or user.has_group('nexora_capital.group_executive')
            or user.has_group('nexora_capital.group_admin')
            or user.has_group('nexora_capital.group_reader')
        ):
            raise AccessError(_("You cannot review this proposal."))

    def _audit_proposal(self):
        for rec in self:
            if not rec.company_id:
                continue
            self.env['nexora.audit.log'].sudo().create({
                'model_name': rec._name,
                'res_id': rec.id,
                'record_name': rec.display_name,
                'action': 'proposal',
                'detail': _("%(user)s stored a draft proposal.", user=rec.author_id.name),
                'user_id': rec.author_id.id,
                'company_id': rec.company_id.id,
            })

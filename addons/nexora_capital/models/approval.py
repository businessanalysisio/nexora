# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import fields, models, _
from odoo.exceptions import UserError


class ApprovalStep(models.Model):
    _name = 'nexora.approval.step'
    _description = 'Capital approval step'
    _inherit = ['nexora.security.mixin']
    _order = 'request_id, sequence, id'

    request_id = fields.Many2one(
        'nexora.capital.request', required=True, ondelete='cascade', index=True,
    )
    company_id = fields.Many2one(related='request_id.company_id', store=True, index=True)
    sequence = fields.Integer(required=True, default=10)
    name = fields.Char(required=True)
    group_id = fields.Many2one('res.groups', required=True, string='Approver role')
    state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('cancelled', 'Cancelled'),
        ],
        default='pending', required=True, index=True,
    )
    user_id = fields.Many2one('res.users', string='Decided by', readonly=True)
    decision_date = fields.Datetime(readonly=True)
    comment = fields.Text(readonly=True)

    def write(self, vals):
        if not self.env.su:
            raise UserError(_("Approval steps change only through the capital workflow."))
        return super().write(vals)

    def unlink(self):
        if not self.env.su:
            raise UserError(_("Approval steps cannot be deleted outside the workflow."))
        return super().unlink()

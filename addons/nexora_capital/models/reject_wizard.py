# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import fields, models, _
from odoo.exceptions import UserError


class RejectWizard(models.TransientModel):
    _name = 'nexora.reject.wizard'
    _description = 'Reject a capital request'

    request_id = fields.Many2one('nexora.capital.request', required=True)
    company_id = fields.Many2one(related='request_id.company_id', store=True, index=True)
    reason = fields.Text(required=True)

    def action_confirm(self):
        self.ensure_one()
        if not self.reason or not self.reason.strip():
            raise UserError(_("A rejection reason is required."))
        self.request_id.action_reject(self.reason.strip())
        return {'type': 'ir.actions.act_window_close'}

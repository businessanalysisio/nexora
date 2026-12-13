# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AuditLog(models.Model):
    """Append-only log of capital decisions.

    ``write`` and ``unlink`` raise for every user, including the superuser.
    A correction is a new row, not an edit.
    """

    _name = 'nexora.audit.log'
    _description = 'Nexora audit log'
    _order = 'event_date desc, id desc'

    model_name = fields.Char(required=True, index=True)
    res_id = fields.Integer(required=True, index=True)
    record_name = fields.Char()
    action = fields.Selection(
        [
            ('create', 'Created'),
            ('submit', 'Submitted'),
            ('approve', 'Approved'),
            ('reject', 'Rejected'),
            ('cancel', 'Cancelled'),
            ('reset', 'Reset to draft'),
            ('disburse', 'Disbursement recorded'),
            ('reconcile', 'Reconciled'),
            ('proposal', 'Draft proposal'),
        ],
        required=True, index=True,
    )
    detail = fields.Text()
    user_id = fields.Many2one('res.users', required=True, index=True)
    company_id = fields.Many2one('res.company', required=True, index=True)
    event_date = fields.Datetime(default=fields.Datetime.now, required=True, index=True)

    _model_res_idx = models.Index('(model_name, res_id)')

    def write(self, vals):
        raise UserError(_("Audit log entries are immutable."))

    def unlink(self):
        raise UserError(_("Audit log entries cannot be deleted."))

    def copy(self, default=None):
        raise UserError(_("Audit log entries cannot be duplicated."))

    @api.model_create_multi
    def create(self, vals_list):
        # Creation is the only mutation. Callers use sudo so ordinary roles
        # do not need a create permission they could abuse.
        return super().create(vals_list)

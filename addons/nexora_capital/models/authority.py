# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AuthorityRule(models.Model):
    """Amount threshold that decides who must approve a capital request.

    The figures shipped in the sample data are illustrative. They are not
    an approved delegation of authority.
    """

    _name = 'nexora.authority.rule'
    _description = 'Authority rule'
    _inherit = ['nexora.security.mixin']
    _order = 'company_id, sequence, id'

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10, required=True)
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    group_id = fields.Many2one('res.groups', required=True, string='Approver role')
    min_amount = fields.Monetary(default=0.0, required=True)
    max_amount = fields.Monetary(
        default=0.0,
        help='Upper bound inclusive. Leave at 0 for no upper bound.',
    )
    active = fields.Boolean(default=True)

    @api.constrains('min_amount', 'max_amount')
    def _check_bounds(self):
        for rule in self:
            if rule.min_amount < 0:
                raise ValidationError(_("The minimum amount cannot be negative."))
            if rule.max_amount and rule.max_amount < rule.min_amount:
                raise ValidationError(_("The maximum amount cannot be below the minimum."))

    @api.model_create_multi
    def create(self, vals_list):
        self._nexora_block_ai()
        return super().create(vals_list)

    def write(self, vals):
        self._nexora_block_ai()
        return super().write(vals)

    def unlink(self):
        self._nexora_block_ai()
        return super().unlink()

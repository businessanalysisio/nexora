# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models


class OrgUnit(models.Model):
    _name = 'nexora.org.unit'
    _description = 'Organisation unit'
    _inherit = ['nexora.security.mixin']
    _parent_name = 'parent_id'
    _parent_store = True
    _order = 'company_id, name'

    name = fields.Char(required=True)
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    parent_id = fields.Many2one(
        'nexora.org.unit', string='Parent unit', index=True,
        check_company=True, ondelete='restrict',
    )
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('nexora.org.unit', 'parent_id', string='Child units')
    manager_id = fields.Many2one('res.users', string='Manager', check_company=True)
    note = fields.Text()
    active = fields.Boolean(default=True)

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

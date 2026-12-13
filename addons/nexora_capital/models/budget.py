# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class ProjectBudget(models.Model):
    _name = 'nexora.project.budget'
    _description = 'Project budget'
    _inherit = ['mail.thread', 'nexora.security.mixin']
    _order = 'project_id, id desc'

    name = fields.Char(required=True, tracking=True)
    project_id = fields.Many2one(
        'project.project', required=True, index=True, ondelete='restrict',
        check_company=True,
    )
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed')],
        default='draft', required=True, tracking=True,
    )
    line_ids = fields.One2many('nexora.budget.line', 'budget_id', string='Lines')
    planned_total = fields.Monetary(compute='_compute_planned_total', store=True)
    capital_limit = fields.Monetary(
        string='Capital envelope',
        tracking=True,
        help='Maximum capital that can be requested against this confirmed budget.',
    )
    note = fields.Text()

    @api.depends('line_ids.planned_amount')
    def _compute_planned_total(self):
        for budget in self:
            budget.planned_total = sum(budget.line_ids.mapped('planned_amount'))

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id and self.project_id.company_id:
            self.company_id = self.project_id.company_id

    @api.constrains('project_id', 'company_id')
    def _check_project_company(self):
        for budget in self:
            if budget.project_id.company_id and budget.project_id.company_id != budget.company_id:
                raise ValidationError(_("The budget and its project must belong to the same legal entity."))

    @api.constrains('capital_limit')
    def _check_capital_limit(self):
        for budget in self:
            if budget.capital_limit < 0:
                raise ValidationError(_("The capital envelope cannot be negative."))

    def action_confirm(self):
        for budget in self:
            budget._nexora_block_ai()
            if not (
                self.env.user.has_group('nexora_capital.group_pm')
                or self.env.user.has_group('nexora_capital.group_admin')
            ):
                raise AccessError(_("Only a project manager can confirm a budget."))
            if budget.capital_limit <= 0:
                raise UserError(_("Set a positive capital envelope before confirming the budget."))
            if not budget.line_ids:
                raise UserError(_("Add at least one budget line before confirming."))
        self.write({'state': 'confirmed'})
        return True

    def write(self, vals):
        self._nexora_block_ai()
        if 'capital_limit' in vals and not self.env.su:
            for budget in self:
                committed = budget._committed_amount()
                if vals['capital_limit'] < committed:
                    raise UserError(_(
                        "The capital envelope cannot drop below %(committed).2f already committed on this budget.",
                        committed=committed,
                    ))
        return super().write(vals)

    def _committed_amount(self):
        self.ensure_one()
        requests = self.env['nexora.capital.request'].search([
            ('budget_id', '=', self.id),
            ('state', 'in', ('submitted', 'approved', 'disbursed', 'reconciled')),
        ])
        return sum(requests.mapped('amount'))

    @api.model_create_multi
    def create(self, vals_list):
        self._nexora_block_ai()
        return super().create(vals_list)


class BudgetLine(models.Model):
    _name = 'nexora.budget.line'
    _description = 'Project budget line'
    _inherit = ['nexora.security.mixin']
    _order = 'budget_id, id'

    budget_id = fields.Many2one(
        'nexora.project.budget', required=True, ondelete='cascade', index=True,
    )
    company_id = fields.Many2one(related='budget_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='budget_id.currency_id')
    name = fields.Char(required=True)
    category = fields.Selection(
        [('revenue', 'Revenue'), ('cost', 'Cost'), ('capex', 'Capital')],
        required=True, default='cost',
    )
    planned_amount = fields.Monetary(required=True)

    @api.constrains('planned_amount')
    def _check_amount(self):
        for line in self:
            if line.planned_amount < 0:
                raise ValidationError(_("Planned amounts cannot be negative."))

    @api.model_create_multi
    def create(self, vals_list):
        self._nexora_block_ai()
        return super().create(vals_list)

    def write(self, vals):
        self._nexora_block_ai()
        return super().write(vals)

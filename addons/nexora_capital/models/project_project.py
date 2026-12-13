# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    nexora_budget_ids = fields.One2many(
        'nexora.project.budget', 'project_id', string='Budgets',
    )
    nexora_budget_total = fields.Monetary(
        string='Confirmed budget',
        currency_field='currency_id',
        compute='_compute_nexora_figures',
    )
    nexora_capital_limit = fields.Monetary(
        string='Capital envelope',
        currency_field='currency_id',
        compute='_compute_nexora_figures',
    )
    nexora_verified_revenue = fields.Monetary(
        string='Verified revenue',
        currency_field='currency_id',
        compute='_compute_nexora_figures',
    )
    nexora_verified_cost = fields.Monetary(
        string='Verified cost',
        currency_field='currency_id',
        compute='_compute_nexora_figures',
    )

    @api.depends('nexora_budget_ids.state', 'nexora_budget_ids.planned_total', 'nexora_budget_ids.capital_limit')
    def _compute_nexora_figures(self):
        Source = self.env['nexora.source.entry']
        for project in self:
            confirmed = project.nexora_budget_ids.filtered(lambda b: b.state == 'confirmed')
            project.nexora_budget_total = sum(confirmed.mapped('planned_total'))
            project.nexora_capital_limit = sum(confirmed.mapped('capital_limit'))
            entries = Source.search([
                ('project_id', '=', project.id),
                ('verified', '=', True),
            ])
            project.nexora_verified_revenue = sum(
                entries.filtered(lambda e: e.entry_type == 'revenue').mapped('amount')
            )
            project.nexora_verified_cost = sum(
                entries.filtered(lambda e: e.entry_type == 'cost').mapped('amount')
            )

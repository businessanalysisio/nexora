# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError


class ExecutiveDashboard(models.Model):
    """One row per legal entity. Every total names the records it came from."""

    _name = 'nexora.executive.dashboard'
    _description = 'Executive dashboard'
    _order = 'company_id'

    name = fields.Char(required=True)
    company_id = fields.Many2one('res.company', required=True, index=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    verified_revenue = fields.Monetary(compute='_compute_figures')
    verified_cost = fields.Monetary(compute='_compute_figures')
    verified_margin = fields.Monetary(compute='_compute_figures')
    budget_total = fields.Monetary(compute='_compute_figures')
    capital_limit = fields.Monetary(string='Capital envelope', compute='_compute_figures')
    pending_request_amount = fields.Monetary(compute='_compute_figures')
    approved_request_amount = fields.Monetary(compute='_compute_figures')
    disbursed_amount = fields.Monetary(compute='_compute_figures')
    open_request_count = fields.Integer(compute='_compute_figures')
    unverified_entry_count = fields.Integer(compute='_compute_figures')
    projects_missing_sources = fields.Integer(compute='_compute_figures')
    variance_count = fields.Integer(compute='_compute_figures')
    project_count = fields.Integer(compute='_compute_figures')
    data_as_of = fields.Datetime(compute='_compute_figures')
    source_note = fields.Text(compute='_compute_figures')

    _company_unique = models.Constraint(
        'UNIQUE(company_id)',
        'Each legal entity has one executive dashboard.',
    )

    @api.depends('company_id')
    def _compute_figures(self):
        Project = self.env['project.project']
        Budget = self.env['nexora.project.budget']
        Source = self.env['nexora.source.entry']
        Request = self.env['nexora.capital.request']
        Disbursement = self.env['nexora.disbursement']
        for dash in self:
            company = dash.company_id
            projects = Project.search([('company_id', '=', company.id)])
            budgets = Budget.search([
                ('company_id', '=', company.id),
                ('state', '=', 'confirmed'),
            ])
            verified = Source.search([
                ('company_id', '=', company.id),
                ('verified', '=', True),
            ])
            unverified = Source.search_count([
                ('company_id', '=', company.id),
                ('verified', '=', False),
            ])
            requests = Request.search([('company_id', '=', company.id)])
            revenue = sum(verified.filtered(lambda e: e.entry_type == 'revenue').mapped('amount'))
            cost = sum(verified.filtered(lambda e: e.entry_type == 'cost').mapped('amount'))
            pending = requests.filtered(lambda r: r.state == 'submitted')
            approved = requests.filtered(lambda r: r.state == 'approved')
            disbursed = requests.filtered(lambda r: r.state in ('disbursed', 'reconciled'))
            projects_with_facts = set(verified.mapped('project_id').ids)
            missing = len([project for project in projects if project.id not in projects_with_facts])
            dash.project_count = len(projects)
            dash.budget_total = sum(budgets.mapped('planned_total'))
            dash.capital_limit = sum(budgets.mapped('capital_limit'))
            dash.verified_revenue = revenue
            dash.verified_cost = cost
            dash.verified_margin = revenue - cost
            dash.pending_request_amount = sum(pending.mapped('amount'))
            dash.approved_request_amount = sum(approved.mapped('amount'))
            dash.disbursed_amount = sum(disbursed.mapped('amount'))
            dash.open_request_count = len(requests.filtered(
                lambda r: r.state in ('draft', 'submitted', 'approved')
            ))
            dash.unverified_entry_count = unverified
            dash.projects_missing_sources = missing
            dash.variance_count = Disbursement.search_count([
                ('company_id', '=', company.id),
                ('state', '=', 'variance'),
            ])
            dash.data_as_of = fields.Datetime.now()
            note = _(
                "Figures for %(company)s. Verified revenue and cost come only from "
                "nexora.source.entry rows with verified set. Unverified rows, other "
                "legal entities, and records you cannot read are excluded. "
                "This is not a statutory ledger: the accounting localisation is still an open decision. "
                "Capital amounts come from nexora.capital.request. "
                "Disbursement totals come from requests in Disbursed or Reconciled.",
                company=company.display_name,
            )
            if missing:
                note = _(
                    "%(note)s %(count)s project(s) have no verified source entries.",
                    note=note,
                    count=missing,
                )
            if unverified:
                note = _(
                    "%(note)s %(count)s source entries are present but not verified, so they are not in the totals.",
                    note=note,
                    count=unverified,
                )
            dash.source_note = note

    @api.model
    def get_or_create_for_current_company(self):
        if self.env.user.has_group('nexora_capital.group_ai') and not self.env.su:
            # The agent reads the dashboard through search; it does not create rows.
            dash = self.search([('company_id', '=', self.env.company.id)], limit=1)
            if not dash:
                raise AccessError(_("No dashboard record is available for this legal entity."))
        else:
            dash = self.search([('company_id', '=', self.env.company.id)], limit=1)
            if not dash:
                dash = self.sudo().create({
                    'company_id': self.env.company.id,
                    'name': _("%s dashboard", self.env.company.name),
                })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Executive dashboard'),
            'res_model': 'nexora.executive.dashboard',
            'res_id': dash.id,
            'view_mode': 'form',
            'target': 'current',
        }

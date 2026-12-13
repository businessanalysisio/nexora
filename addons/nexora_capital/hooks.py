# Part of Nexora Capital OS. License LGPL-3.0.

import logging
import os

from odoo import Command

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Load fictional sample data once.

    Re-running module updates does not call this hook. The rows are sample
    data for the MVP environment, not a decision about the owner's entities,
    thresholds or chart of accounts.
    """
    if env['nexora.authority.rule'].sudo().search_count([]):
        _logger.info("Nexora sample data already present; skipping seed.")
        return
    _seed(env)


def _seed(env):
    password = os.environ.get('NEXORA_DEMO_PASSWORD', 'nexora-demo')
    admin_password = os.environ.get('ODOO_ADMIN_USER_PASSWORD', 'admin')
    env = env(context=dict(
        env.context,
        tracking_disable=True,
        mail_create_nosubscribe=True,
        mail_notrack=True,
        no_reset_password=True,
        nexora_seed=True,
    ))
    usd = env.ref('base.USD')
    main = env.ref('base.main_company')
    main.write({'name': 'Lumenforge Holdings'})
    if main.currency_id != usd:
        try:
            main.currency_id = usd
        except Exception:
            _logger.exception("Left Lumenforge currency as %s", main.currency_id.name)
    bramble = env['res.company'].create({
        'name': 'Bramble and Pike',
        'currency_id': usd.id,
    })

    group_pm = env.ref('nexora_capital.group_pm')
    group_finance = env.ref('nexora_capital.group_finance')
    group_approver = env.ref('nexora_capital.group_approver')
    group_executive = env.ref('nexora_capital.group_executive')
    group_reader = env.ref('nexora_capital.group_reader')
    group_ai = env.ref('nexora_capital.group_ai')
    group_admin = env.ref('nexora_capital.group_admin')
    project_user = env.ref('project.group_project_user')
    sale_all = env.ref('sales_team.group_sale_salesman_all_leads')

    def run_as(user, record):
        """Switch user without keeping the installer's allowed companies."""
        return record.with_user(user).with_context(
            allowed_company_ids=user.company_ids.ids,
        )

    def make_user(name, login, company, groups):
        return env['res.users'].create({
            'name': name,
            'login': login,
            'email': login,
            'password': password,
            'company_id': company.id,
            'company_ids': [Command.set([company.id])],
            'group_ids': [Command.link(group.id) for group in groups],
        })

    ceo = make_user('Gia Lang', 'gia.lang@lumenforge.example', main, [group_executive])
    cfo = make_user('Marco Est', 'marco.est@lumenforge.example', main, [group_approver])
    pm = make_user(
        'Priya Dal', 'priya.dal@lumenforge.example', main,
        [group_pm, project_user, sale_all],
    )
    finance = make_user('Nora Kim', 'nora.kim@lumenforge.example', main, [group_finance])
    make_user('Sable Orth', 'board.reader@lumenforge.example', main, [group_reader])
    make_user('Bao An', 'bao.an@lumenforge.example', main, [group_reader])
    make_user('Nexora Agent', 'agent.reader@lumenforge.example', main, [group_ai])
    bramble_pm = make_user(
        'Ellis Ward', 'ellis.ward@bramblepike.example', bramble,
        [group_pm, project_user],
    )
    bramble_cfo = make_user(
        'Remy Cole', 'remy.cole@bramblepike.example', bramble, [group_approver],
    )

    admin = env.ref('base.user_admin')
    multi_company = env.ref('base.group_multi_company')
    admin.write({
        'password': admin_password,
        'company_ids': [Command.link(main.id), Command.link(bramble.id)],
        'group_ids': [Command.link(group_admin.id), Command.link(multi_company.id)],
    })
    for person in (ceo, cfo, pm, finance, bramble_pm, bramble_cfo):
        person.write({'group_ids': [Command.link(multi_company.id)]})

    copperline = env['res.partner'].create({
        'name': 'Copperline Studio',
        'company_id': main.id,
        'customer_rank': 1,
        'email': 'hello@copperline.example',
        'is_company': True,
    })
    fieldnote = env['res.partner'].create({
        'name': 'Fieldnote Cooperative',
        'company_id': main.id,
        'customer_rank': 1,
        'email': 'studio@fieldnote.example',
        'is_company': True,
    })
    northglass = env['res.partner'].create({
        'name': 'Northglass Atelier',
        'company_id': bramble.id,
        'customer_rank': 1,
        'email': 'desk@northglass.example',
        'is_company': True,
    })

    delivery = env['nexora.org.unit'].create({
        'name': 'Project delivery',
        'company_id': main.id,
        'manager_id': pm.id,
    })
    env['nexora.org.unit'].create({
        'name': 'Capital governance',
        'company_id': main.id,
        'parent_id': delivery.id,
        'manager_id': cfo.id,
    })
    env['nexora.org.unit'].create({
        'name': 'Operations',
        'company_id': bramble.id,
        'manager_id': bramble_pm.id,
    })

    def make_project(name, partner, company, manager):
        return env['project.project'].with_company(company).create({
            'name': name,
            'partner_id': partner.id,
            'company_id': company.id,
            'user_id': manager.id,
            'privacy_visibility': 'followers',
        })

    harbor = make_project('Harborlight Retrofit', copperline, main, pm)
    glass = make_project('Glasshouse Archive', fieldnote, main, pm)
    pike = make_project('Pike Market Hall', northglass, bramble, bramble_pm)
    for project, title in (
        (harbor, 'Site survey'),
        (glass, 'Archive index'),
        (pike, 'Hall measurement'),
    ):
        env['project.task'].create({
            'name': title,
            'project_id': project.id,
        })

    def make_contract(partner, company, project, value, start, end):
        return env['sale.order'].with_company(company).create({
            'partner_id': partner.id,
            'company_id': company.id,
            'nexora_is_contract': True,
            'nexora_project_id': project.id,
            'nexora_contract_value': value,
            'nexora_contract_start': start,
            'nexora_contract_end': end,
            'origin': project.name,
        })

    make_contract(copperline, main, harbor, 180000, '2026-03-01', '2026-12-15')
    make_contract(fieldnote, main, glass, 64000, '2026-06-01', '2027-02-28')
    make_contract(northglass, bramble, pike, 48000, '2026-04-01', '2026-11-30')

    env['crm.lead'].with_company(main).create({
        'name': 'Copperline Studio — Harborlight follow-on',
        'type': 'opportunity',
        'partner_id': copperline.id,
        'company_id': main.id,
        'expected_revenue': 40000,
        'user_id': pm.id,
    })

    def make_budget(project, company, manager, planned, capital, lines):
        budget = env['nexora.project.budget'].with_company(company).create({
            'name': f'{project.name} budget',
            'project_id': project.id,
            'company_id': company.id,
            'capital_limit': capital,
            'line_ids': [Command.create(line) for line in lines],
        })
        run_as(manager, budget).action_confirm()
        return budget

    harbor_budget = make_budget(harbor, main, pm, 250000, 120000, [
        {'name': 'Contract revenue', 'category': 'revenue', 'planned_amount': 180000},
        {'name': 'Delivery cost', 'category': 'cost', 'planned_amount': 70000},
        {'name': 'Capital works', 'category': 'capex', 'planned_amount': 120000},
    ])
    glass_budget = make_budget(glass, main, pm, 90000, 40000, [
        {'name': 'Archive fees', 'category': 'revenue', 'planned_amount': 64000},
        {'name': 'Conservation cost', 'category': 'cost', 'planned_amount': 26000},
        {'name': 'Capital fit-out', 'category': 'capex', 'planned_amount': 40000},
    ])
    pike_budget = make_budget(pike, bramble, bramble_pm, 70000, 30000, [
        {'name': 'Hall revenue', 'category': 'revenue', 'planned_amount': 48000},
        {'name': 'Fit-out cost', 'category': 'cost', 'planned_amount': 22000},
        {'name': 'Capital works', 'category': 'capex', 'planned_amount': 30000},
    ])

    def make_rule(name, company, group, sequence, minimum):
        env['nexora.authority.rule'].create({
            'name': name,
            'company_id': company.id,
            'group_id': group.id,
            'sequence': sequence,
            'min_amount': minimum,
            'max_amount': 0,
        })

    # Illustrative thresholds. Not an approved delegation of authority.
    make_rule('CFO review', main, group_approver, 10, 0)
    make_rule('CEO review above 50000', main, group_executive, 20, 50000)
    make_rule('Local approver', bramble, group_approver, 10, 0)

    Source = env['nexora.source.entry']
    run_as(finance, Source).create({
        'name': 'Harborlight progress invoice',
        'project_id': harbor.id,
        'company_id': main.id,
        'entry_type': 'revenue',
        'amount': 60000,
        'date': '2026-09-30',
        'source_kind': 'invoice',
        'source_ref': 'INV-DEMO-1001',
        'verified': True,
    })
    run_as(finance, Source).create({
        'name': 'Harborlight subcontractor bill',
        'project_id': harbor.id,
        'company_id': main.id,
        'entry_type': 'cost',
        'amount': 22000,
        'date': '2026-10-15',
        'source_kind': 'bill',
        'source_ref': 'BILL-DEMO-2001',
        'verified': True,
    })
    run_as(pm, Source).create({
        'name': 'Harborlight unconfirmed accrual',
        'project_id': harbor.id,
        'company_id': main.id,
        'entry_type': 'cost',
        'amount': 5000,
        'date': '2026-11-30',
        'source_kind': 'manual',
        'source_ref': 'NOTE-DEMO-1',
        'verified': False,
        'note': 'Not verified. Excluded from the executive dashboard.',
    })

    Request = env['nexora.capital.request']

    def draft(project, budget, company, requester, amount, purpose, key):
        return Request.with_company(company).with_context(nexora_seed=True).create({
            'project_id': project.id,
            'budget_id': budget.id,
            'company_id': company.id,
            'requester_id': requester.id,
            'amount': amount,
            'purpose': purpose,
            'idempotency_key': key,
        })

    mobilisation = draft(
        harbor, harbor_budget, main, pm, 10000,
        'Mobilisation advance for Harborlight', 'seed-harbor-mobilisation',
    )
    run_as(pm, mobilisation).action_submit()
    run_as(cfo, mobilisation).action_approve()
    run_as(finance, mobilisation).action_record_disbursement()
    disb = mobilisation.disbursement_ids
    run_as(finance, disb).write({
        'source_ref': 'BANK-DEMO-3001',
        'source_amount': 10000,
    })
    run_as(finance, disb).action_reconcile()

    survey = draft(
        harbor, harbor_budget, main, pm, 25000,
        'Survey and scaffolding package', 'seed-harbor-survey',
    )
    run_as(pm, survey).action_submit()

    facade = draft(
        harbor, harbor_budget, main, pm, 80000,
        'Facade package above the illustrative CEO threshold', 'seed-harbor-facade',
    )
    run_as(pm, facade).action_submit()

    draft(
        glass, glass_budget, main, pm, 15000,
        'Archive shelving deposit, not yet submitted', 'seed-glass-draft',
    )
    rejected = draft(
        glass, glass_budget, main, pm, 18000,
        'Lighting rig requested without an evidence pack', 'seed-glass-rejected',
    )
    run_as(pm, rejected).action_submit()
    run_as(cfo, rejected).action_reject('Evidence pack is incomplete.')

    pike_request = draft(
        pike, pike_budget, bramble, bramble_pm, 12000,
        'Market hall joinery package', 'seed-pike-joinery',
    )
    run_as(bramble_pm, pike_request).action_submit()

    for company in (main, bramble):
        env['nexora.executive.dashboard'].create({
            'name': f'{company.name} dashboard',
            'company_id': company.id,
        })
    _logger.info(
        "Nexora sample data ready. Survey request %s is waiting for %s. CEO login %s. Bramble approver %s.",
        survey.name, cfo.login, ceo.login, bramble_cfo.login,
    )

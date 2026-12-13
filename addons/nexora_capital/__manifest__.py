# Part of Nexora Capital OS. License LGPL-3.0.

{
    'name': 'Nexora Capital OS',
    'version': '20.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Controlled capital requests, approvals and draft AI proposals on Odoo',
    'description': """
Nexora Capital OS
==================
Extends standard Odoo CRM, sales and projects with the capital-control
workflow the standard apps do not provide: project budgets, an authority
matrix, multi-level approval, disbursement recording, an immutable audit
log, and AI draft proposals.

The agent user can read permitted data and create draft proposals.
There is no action that lets that user approve, pay or disburse.
    """,
    'author': 'Nexora',
    'license': 'LGPL-3',
    'depends': [
        'crm',
        'sale_management',
        'project',
        'mail',
    ],
    'data': [
        'security/security.xml',
        'security/ir.access.csv',
        'data/sequence.xml',
        'views/org_unit_views.xml',
        'views/budget_views.xml',
        'views/source_entry_views.xml',
        'views/authority_views.xml',
        'views/capital_request_views.xml',
        'views/disbursement_views.xml',
        'views/proposal_views.xml',
        'views/audit_views.xml',
        'views/dashboard_views.xml',
        'views/sale_order_views.xml',
        'views/project_views.xml',
        'views/menus.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'application': True,
    'installable': True,
}

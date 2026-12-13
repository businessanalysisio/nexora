# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import fields, models


class SaleOrder(models.Model):
    """Commercial contract on the standard sales order.

    Country accounting localisation is not confirmed, so the contract value
    used by Nexora is stored explicitly. Order lines can be added later
    without changing this link.
    """

    _inherit = 'sale.order'

    nexora_is_contract = fields.Boolean(
        string='Commercial contract',
        help='Marks this sales order as the contract record in the Nexora journey.',
    )
    nexora_contract_start = fields.Date(string='Contract start')
    nexora_contract_end = fields.Date(string='Contract end')
    nexora_contract_value = fields.Monetary(
        string='Contract value',
        currency_field='currency_id',
        help='Commercial value tracked by Nexora until a statutory pricelist and tax setup exist.',
    )
    nexora_project_id = fields.Many2one(
        'project.project', string='Nexora project',
        check_company=True, index=True,
    )

# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import _, models
from odoo.exceptions import AccessError

AI_GROUP = 'nexora_capital.group_ai'


class NexoraSecurityMixin(models.AbstractModel):
    _name = 'nexora.security.mixin'
    _description = 'Shared guard that blocks the Nexora agent user from mutations'

    def _nexora_block_ai(self):
        """Refuse mutations from the dedicated agent user.

        Superuser writes from workflow methods are allowed. A normal RPC
        call, including one that passes a custom context, is not superuser
        and is refused when the caller is the agent group.
        """
        user = self.env.user
        if self.env.su:
            return
        if user.has_group(AI_GROUP):
            raise AccessError(_("The Nexora agent user cannot change this record."))

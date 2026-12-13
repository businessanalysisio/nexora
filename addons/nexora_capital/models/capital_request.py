# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError

OPEN_STATES = ('submitted', 'approved', 'disbursed', 'reconciled')


class CapitalRequest(models.Model):
    _name = 'nexora.capital.request'
    _description = 'Capital allocation request'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'nexora.security.mixin']
    _order = 'id desc'

    name = fields.Char(required=True, copy=False, default='New', readonly=True)
    company_id = fields.Many2one(
        'res.company', required=True, index=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    project_id = fields.Many2one(
        'project.project', required=True, index=True, ondelete='restrict',
        check_company=True, tracking=True,
    )
    budget_id = fields.Many2one(
        'nexora.project.budget', index=True, ondelete='restrict',
        check_company=True, tracking=True,
    )
    requester_id = fields.Many2one(
        'res.users', required=True, index=True, default=lambda self: self.env.user,
        tracking=True,
    )
    amount = fields.Monetary(tracking=True)
    purpose = fields.Text(required=True)
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('disbursed', 'Disbursed'),
            ('reconciled', 'Reconciled'),
            ('cancelled', 'Cancelled'),
        ],
        default='draft', required=True, tracking=True, index=True, copy=False,
    )
    idempotency_key = fields.Char(copy=False, index=True)
    approval_step_ids = fields.One2many(
        'nexora.approval.step', 'request_id', string='Approval steps',
    )
    disbursement_ids = fields.One2many(
        'nexora.disbursement', 'request_id', string='Disbursements',
    )
    rejection_reason = fields.Text(readonly=True, copy=False)
    budget_remaining = fields.Monetary(compute='_compute_budget_remaining')
    note = fields.Text()

    _idempotency_company_uniq = models.Constraint(
        'UNIQUE(company_id, idempotency_key)',
        'A capital request with this idempotency key already exists for this legal entity.',
    )

    @api.depends('budget_id', 'budget_id.capital_limit', 'amount', 'state')
    def _compute_budget_remaining(self):
        for req in self:
            req.budget_remaining = req._remaining_envelope(exclude_self=True)

    def _remaining_envelope(self, exclude_self=True):
        self.ensure_one()
        if not self.budget_id:
            return 0.0
        domain = [
            ('budget_id', '=', self.budget_id.id),
            ('state', 'in', list(OPEN_STATES)),
        ]
        if exclude_self and self.id:
            domain.append(('id', '!=', self.id))
        others = self.search(domain)
        return self.budget_id.capital_limit - sum(others.mapped('amount'))

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id and self.project_id.company_id:
            self.company_id = self.project_id.company_id
        if self.project_id:
            budget = self.project_id.nexora_budget_ids.filtered(lambda b: b.state == 'confirmed')[:1]
            if budget:
                self.budget_id = budget

    @api.constrains('project_id', 'company_id', 'budget_id')
    def _check_same_entity(self):
        for req in self:
            if req.project_id.company_id and req.project_id.company_id != req.company_id:
                raise ValidationError(_("The project belongs to a different legal entity."))
            if req.budget_id and req.budget_id.company_id != req.company_id:
                raise ValidationError(_("The budget belongs to a different legal entity."))
            if req.budget_id and req.budget_id.project_id != req.project_id:
                raise ValidationError(_("The budget is not attached to this project."))

    @api.model_create_multi
    def create(self, vals_list):
        seeding = self.env.context.get('nexora_seed')
        if not seeding:
            self._nexora_block_ai()
        for vals in vals_list:
            if vals.get('idempotency_key') == '':
                vals['idempotency_key'] = False
            if not seeding and not self.env.su:
                vals['requester_id'] = self.env.user.id
            vals.setdefault('company_id', self.env.company.id)
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('nexora.capital.request') or 'New'
            key = vals.get('idempotency_key')
            if key:
                existing = self.sudo().search([
                    ('idempotency_key', '=', key),
                    ('company_id', '=', vals['company_id']),
                ], limit=1)
                if existing:
                    raise UserError(_(
                        "Idempotency key %(key)s is already used by %(name)s.",
                        key=key,
                        name=existing.display_name,
                    ))
        records = super().create(vals_list)
        for rec in records:
            actor = rec.requester_id if seeding else self.env.user
            rec._audit('create', _("%(user)s created the capital request.", user=actor.name), actor=actor)
        return records

    def write(self, vals):
        if 'state' in vals and not self.env.su:
            raise UserError(_("Capital request state changes only through the workflow actions."))
        if not self.env.su:
            self._nexora_block_ai()
            frozen_identity = {'requester_id', 'company_id', 'idempotency_key'}
            if frozen_identity.intersection(vals):
                raise UserError(_("Requester, legal entity and idempotency key cannot be edited."))
            for rec in self:
                if rec.state != 'draft' and {'amount', 'project_id', 'budget_id', 'purpose'}.intersection(vals):
                    raise UserError(_("A request that has left draft is frozen. Reject it if it must change."))
        return super().write(vals)

    def unlink(self):
        self._nexora_block_ai()
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft capital request can be deleted."))
        return super().unlink()

    def action_submit(self):
        for req in self:
            actor = self.env.user
            req._check_can_submit(actor)
            rules = req._applicable_rules()
            if not rules:
                raise UserError(_(
                    "No authority rule covers %(amount).2f for %(company)s. "
                    "An administrator has to confirm the matrix before this request can be submitted.",
                    amount=req.amount,
                    company=req.company_id.display_name,
                ))
            req._check_duplicate_open()
            remaining = req._remaining_envelope(exclude_self=True)
            if req.amount > remaining + 0.0001:
                raise UserError(_(
                    "This request is %(amount).2f and the remaining capital envelope is %(remaining).2f.",
                    amount=req.amount,
                    remaining=remaining,
                ))
            Step = self.env['nexora.approval.step'].sudo()
            Step.search([('request_id', '=', req.id)]).unlink()
            for rule in rules:
                Step.create({
                    'request_id': req.id,
                    'sequence': rule.sequence,
                    'name': rule.name,
                    'group_id': rule.group_id.id,
                    'state': 'pending',
                })
            req.sudo().with_context(tracking_disable=True).write({'state': 'submitted'})
            req._audit('submit', _("%(user)s submitted the request for approval.", user=actor.name), actor=actor)
            req._post_decision(_("%(user)s submitted this capital request.", user=actor.name), actor)
        return True

    def action_approve(self):
        for req in self:
            actor = self.env.user
            step = req._check_approver(actor)
            step.sudo().write({
                'state': 'approved',
                'user_id': actor.id,
                'decision_date': fields.Datetime.now(),
            })
            pending = req.sudo().approval_step_ids.filtered(lambda s: s.state == 'pending')
            if not pending:
                req.sudo().with_context(tracking_disable=True).write({'state': 'approved'})
                detail = _("%(user)s gave the final approval.", user=actor.name)
            else:
                nxt = pending.sorted('sequence')[0]
                detail = _(
                    "%(user)s approved step %(step)s. Next step: %(next)s.",
                    user=actor.name,
                    step=step.name,
                    next=nxt.name,
                )
            req._audit('approve', detail, actor=actor)
            req._post_decision(detail, actor)
        return True

    def action_reject(self, reason=None):
        reason = (reason or '').strip()
        if not reason:
            raise UserError(_("A rejection reason is required."))
        for req in self:
            actor = self.env.user
            step = req._check_approver(actor)
            step.sudo().write({
                'state': 'rejected',
                'user_id': actor.id,
                'decision_date': fields.Datetime.now(),
                'comment': reason,
            })
            others = req.sudo().approval_step_ids.filtered(lambda s: s.state == 'pending')
            if others:
                others.write({'state': 'cancelled'})
            req.sudo().with_context(tracking_disable=True).write({
                'state': 'rejected',
                'rejection_reason': reason,
            })
            detail = _("%(user)s rejected the request: %(reason)s", user=actor.name, reason=reason)
            req._audit('reject', detail, actor=actor)
            req._post_decision(detail, actor)
        return True

    def action_open_reject(self):
        self.ensure_one()
        self._check_approver(self.env.user)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reject capital request'),
            'res_model': 'nexora.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_request_id': self.id},
        }

    def action_cancel(self):
        for req in self:
            actor = self.env.user
            req._nexora_block_ai()
            if req.state not in ('draft', 'submitted'):
                raise UserError(_("Only a draft or submitted request can be cancelled."))
            if actor != req.requester_id and not actor.has_group('nexora_capital.group_admin'):
                raise AccessError(_("Only the requester can cancel this request."))
            pending = req.sudo().approval_step_ids.filtered(lambda s: s.state == 'pending')
            if pending:
                pending.write({'state': 'cancelled'})
            req.sudo().with_context(tracking_disable=True).write({'state': 'cancelled'})
            req._audit('cancel', _("%(user)s cancelled the request.", user=actor.name), actor=actor)
        return True

    def action_reset_draft(self):
        for req in self:
            actor = self.env.user
            req._nexora_block_ai()
            if req.state != 'rejected':
                raise UserError(_("Only a rejected request can return to draft."))
            if actor != req.requester_id and not actor.has_group('nexora_capital.group_pm'):
                raise AccessError(_("Only the requester can reset this request to draft."))
            req.sudo().approval_step_ids.unlink()
            req.sudo().with_context(tracking_disable=True).write({
                'state': 'draft',
                'rejection_reason': False,
            })
            req._audit('reset', _("%(user)s returned the request to draft.", user=actor.name), actor=actor)
        return True

    def action_record_disbursement(self):
        for req in self:
            actor = self.env.user
            req._check_can_disburse(actor)
            disbursement = self.env['nexora.disbursement'].create({
                'request_id': req.id,
                'amount': req.amount,
                'recorded_by_id': actor.id,
            })
            req.sudo().with_context(tracking_disable=True).write({'state': 'disbursed'})
            detail = _(
                "%(user)s recorded disbursement %(name)s for %(amount).2f. No payment was sent.",
                user=actor.name,
                name=disbursement.name,
                amount=req.amount,
            )
            req._audit('disburse', detail, actor=actor)
            req._post_decision(detail, actor)
        return True

    def _check_can_submit(self, actor):
        self.ensure_one()
        if actor.has_group('nexora_capital.group_ai'):
            raise AccessError(_("The Nexora agent user cannot submit a capital request."))
        if not actor.has_group('nexora_capital.group_pm'):
            raise AccessError(_("Only a project manager can submit a capital request."))
        if self.requester_id != actor and not self.env.context.get('nexora_seed'):
            raise AccessError(_("Only the requester can submit this capital request."))
        if self.state != 'draft':
            raise UserError(_("Only a draft request can be submitted."))
        missing = []
        if not self.project_id:
            missing.append(_("project"))
        if not self.budget_id:
            missing.append(_("budget"))
        if not self.purpose:
            missing.append(_("purpose"))
        if not self.amount or self.amount <= 0:
            missing.append(_("a positive amount"))
        if missing:
            raise UserError(_(
                "This request is missing %(items)s.",
                items=", ".join(missing),
            ))
        if self.budget_id.state != 'confirmed':
            raise UserError(_("The project budget must be confirmed before the request is submitted."))

    def _applicable_rules(self):
        self.ensure_one()
        rules = self.env['nexora.authority.rule'].search([
            ('company_id', '=', self.company_id.id),
            ('active', '=', True),
            ('min_amount', '<=', self.amount),
        ], order='sequence, id')
        return rules.filtered(lambda rule: not rule.max_amount or self.amount <= rule.max_amount)

    def _check_duplicate_open(self):
        self.ensure_one()
        duplicate = self.search([
            ('id', '!=', self.id),
            ('company_id', '=', self.company_id.id),
            ('project_id', '=', self.project_id.id),
            ('amount', '=', self.amount),
            ('purpose', '=', self.purpose),
            ('state', 'in', ('draft', 'submitted', 'approved', 'disbursed')),
        ], limit=1)
        if duplicate:
            raise UserError(_(
                "Open request %(name)s already matches this project, amount and purpose.",
                name=duplicate.name,
            ))

    def _check_approver(self, actor):
        self.ensure_one()
        if actor.has_group('nexora_capital.group_ai'):
            raise AccessError(_("The Nexora agent user cannot approve or reject a capital request."))
        if self.requester_id == actor:
            raise UserError(_("The requester cannot decide their own capital request."))
        if self.state != 'submitted':
            raise UserError(_("Only a submitted request can be approved or rejected."))
        step = self.approval_step_ids.filtered(lambda s: s.state == 'pending').sorted('sequence')[:1]
        if not step:
            raise UserError(_("There is no pending approval step."))
        if step.group_id not in actor.all_group_ids:
            raise AccessError(_(
                "This step is waiting for %(role)s.",
                role=step.group_id.display_name,
            ))
        return step

    def _check_can_disburse(self, actor):
        self.ensure_one()
        if actor.has_group('nexora_capital.group_ai'):
            raise AccessError(_("The Nexora agent user cannot record or reconcile a disbursement."))
        if not actor.has_group('nexora_capital.group_finance'):
            raise AccessError(_("Only finance can record a disbursement."))
        if self.state != 'approved':
            raise UserError(_("A disbursement is recorded only after the request is fully approved."))
        if self.requester_id == actor:
            raise UserError(_("The requester cannot record the disbursement."))
        approvers = self.approval_step_ids.filtered(lambda s: s.state == 'approved').mapped('user_id')
        if actor in approvers:
            raise UserError(_("An approver of this request cannot record the disbursement."))
        if self.disbursement_ids:
            raise UserError(_("A disbursement is already recorded for this request."))

    def _audit(self, action, detail, actor=None):
        actor = actor or self.env.user
        for rec in self:
            self.env['nexora.audit.log'].sudo().create({
                'model_name': rec._name,
                'res_id': rec.id,
                'record_name': rec.display_name,
                'action': action,
                'detail': detail,
                'user_id': actor.id,
                'company_id': rec.company_id.id,
            })

    def _post_decision(self, body, actor):
        for rec in self:
            partner = actor.partner_id
            rec.sudo().message_post(body=body, author_id=partner.id if partner else False)

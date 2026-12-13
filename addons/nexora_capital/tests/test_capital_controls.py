# Part of Nexora Capital OS. License LGPL-3.0.

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCapitalControls(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(
            cls.env.context,
            tracking_disable=True,
            mail_create_nosubscribe=True,
            mail_notrack=True,
            no_reset_password=True,
        ))
        usd = cls.env.ref('base.USD')
        cls.company = cls.env['res.company'].create({
            'name': 'Test Lumen Entity',
            'currency_id': usd.id,
        })
        cls.other = cls.env['res.company'].create({
            'name': 'Test Other Entity',
            'currency_id': usd.id,
        })
        cls.group_pm = cls.env.ref('nexora_capital.group_pm')
        cls.group_finance = cls.env.ref('nexora_capital.group_finance')
        cls.group_approver = cls.env.ref('nexora_capital.group_approver')
        cls.group_executive = cls.env.ref('nexora_capital.group_executive')
        cls.group_reader = cls.env.ref('nexora_capital.group_reader')
        cls.group_ai = cls.env.ref('nexora_capital.group_ai')
        cls.group_user = cls.env.ref('base.group_user')
        cls.pm = cls._make_user('pm.nexora@example.com', cls.company, [cls.group_pm])
        cls.cfo = cls._make_user('cfo.nexora@example.com', cls.company, [cls.group_approver])
        cls.ceo = cls._make_user('ceo.nexora@example.com', cls.company, [cls.group_executive])
        cls.finance = cls._make_user('finance.nexora@example.com', cls.company, [cls.group_finance])
        cls.board = cls._make_user('board.nexora@example.com', cls.company, [cls.group_reader])
        cls.ai = cls._make_user('agent.nexora@example.com', cls.company, [cls.group_ai])
        cls.outsider = cls._make_user('outsider.nexora@example.com', cls.company, [cls.group_user])
        cls.pm_b = cls._make_user('pm.other.nexora@example.com', cls.other, [cls.group_pm])
        cls.partner = cls.env['res.partner'].create({
            'name': 'Copperline Studio Test',
            'company_id': cls.company.id,
            'customer_rank': 1,
        })
        cls.project = cls.env['project.project'].with_company(cls.company).create({
            'name': 'Harborlight Test',
            'partner_id': cls.partner.id,
            'company_id': cls.company.id,
            'user_id': cls.pm.id,
            'privacy_visibility': 'followers',
        })
        cls.budget = cls.env['nexora.project.budget'].with_company(cls.company).create({
            'name': 'Harborlight test budget',
            'project_id': cls.project.id,
            'company_id': cls.company.id,
            'capital_limit': 100000,
            'line_ids': [Command.create({
                'name': 'Capital works',
                'category': 'capex',
                'planned_amount': 100000,
            })],
        })
        cls.budget.with_user(cls.pm).with_context(allowed_company_ids=cls.pm.company_ids.ids).action_confirm()
        cls.env['nexora.authority.rule'].create([
            {
                'name': 'CFO review',
                'company_id': cls.company.id,
                'group_id': cls.group_approver.id,
                'sequence': 10,
                'min_amount': 0,
                'max_amount': 0,
            },
            {
                'name': 'CEO review above 50000',
                'company_id': cls.company.id,
                'group_id': cls.group_executive.id,
                'sequence': 20,
                'min_amount': 50000,
                'max_amount': 0,
            },
        ])

    @classmethod
    def _make_user(cls, login, company, groups):
        return cls.env['res.users'].create({
            'name': login,
            'login': login,
            'email': login,
            'password': 'test',
            'company_id': company.id,
            'company_ids': [Command.set([company.id])],
            'group_ids': [Command.link(group.id) for group in groups],
        })

    def _request(self, amount, purpose, key, user=None):
        user = user or self.pm
        return self.env['nexora.capital.request'].with_user(user).with_context(allowed_company_ids=user.company_ids.ids).create({
            'project_id': self.project.id,
            'budget_id': self.budget.id,
            'company_id': self.company.id,
            'amount': amount,
            'purpose': purpose,
            'idempotency_key': key,
        })

    def _logs(self, request, action):
        return self.env['nexora.audit.log'].search([
            ('model_name', '=', 'nexora.capital.request'),
            ('res_id', '=', request.id),
            ('action', '=', action),
        ])

    def test_submit_approve_and_audit(self):
        request = self._request(1000, 'Survey package', 'test-approve-1')
        self.assertEqual(request.requester_id, self.pm)
        request.action_submit()
        self.assertEqual(request.state, 'submitted')
        self.assertEqual(len(request.approval_step_ids), 1)
        self.assertTrue(self._logs(request, 'submit'))
        request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()
        self.assertEqual(request.state, 'approved')
        log = self._logs(request, 'approve')
        self.assertEqual(log.user_id, self.cfo)
        self.assertEqual(log.res_id, request.id)

    def test_requester_cannot_approve(self):
        request = self._request(1000, 'Own request', 'test-sod-1')
        request.action_submit()
        with self.assertRaises(UserError):
            request.with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).action_approve()

    def test_pm_role_is_not_enough_to_approve_someone_elses_request(self):
        request = self.env['nexora.capital.request'].with_context(nexora_seed=True).create({
            'project_id': self.project.id,
            'budget_id': self.budget.id,
            'company_id': self.company.id,
            'requester_id': self.cfo.id,
            'amount': 1000,
            'purpose': 'Seeded for separation of duties',
            'idempotency_key': 'test-sod-2',
        })
        request.with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids, nexora_seed=True).action_submit()
        with self.assertRaises(UserError):
            request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()

    def test_large_request_needs_two_levels(self):
        request = self._request(60000, 'Facade package', 'test-two-level')
        request.action_submit()
        self.assertEqual(len(request.approval_step_ids), 2)
        with self.assertRaises(AccessError):
            request.with_user(self.ceo).with_context(allowed_company_ids=self.ceo.company_ids.ids).action_approve()
        request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()
        self.assertEqual(request.state, 'submitted')
        with self.assertRaises(AccessError):
            request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()
        request.with_user(self.ceo).with_context(allowed_company_ids=self.ceo.company_ids.ids).action_approve()
        self.assertEqual(request.state, 'approved')

    def test_finance_disburses_and_reconciles(self):
        request = self._request(2000, 'Mobilisation', 'test-disburse')
        request.action_submit()
        request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()
        with self.assertRaises(AccessError):
            request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_record_disbursement()
        with self.assertRaises(AccessError):
            request.with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).action_record_disbursement()
        request.with_user(self.finance).with_context(allowed_company_ids=self.finance.company_ids.ids).action_record_disbursement()
        self.assertEqual(request.state, 'disbursed')
        self.assertTrue(self._logs(request, 'disburse'))
        disbursement = request.disbursement_ids
        with self.assertRaises(UserError):
            disbursement.with_user(self.finance).with_context(allowed_company_ids=self.finance.company_ids.ids).action_reconcile()
        disbursement.with_user(self.finance).with_context(allowed_company_ids=self.finance.company_ids.ids).write({
            'source_ref': 'BANK-TEST-1',
            'source_amount': 2000,
        })
        disbursement.with_user(self.finance).with_context(allowed_company_ids=self.finance.company_ids.ids).action_reconcile()
        self.assertEqual(disbursement.state, 'reconciled')
        self.assertEqual(request.state, 'reconciled')

    def test_approver_cannot_also_disburse(self):
        request = self._request(1500, 'Joinery', 'test-same-person')
        request.action_submit()
        both = self.cfo
        both.write({'group_ids': [Command.link(self.group_finance.id)]})
        both.invalidate_recordset()
        request.with_user(both).with_context(allowed_company_ids=both.company_ids.ids).action_approve()
        with self.assertRaises(UserError):
            request.with_user(both).with_context(allowed_company_ids=both.company_ids.ids).action_record_disbursement()

    def test_direct_state_write_is_refused(self):
        request = self._request(1000, 'Frozen', 'test-state-write')
        with self.assertRaises(UserError):
            request.with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).write({'state': 'approved'})
        with self.assertRaises(UserError):
            request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).write({'state': 'approved'})

    def test_duplicate_idempotency_key(self):
        self._request(1000, 'First', 'test-dup-key')
        with self.assertRaises(UserError):
            self._request(1000, 'First again', 'test-dup-key')

    def test_duplicate_open_request_is_blocked(self):
        first = self._request(1100, 'Same package', 'test-dup-open-1')
        first.action_submit()
        second = self._request(1100, 'Same package', 'test-dup-open-2')
        with self.assertRaises(UserError):
            second.action_submit()

    def test_missing_budget_and_over_envelope(self):
        missing = self.env['nexora.capital.request'].with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).create({
            'project_id': self.project.id,
            'company_id': self.company.id,
            'amount': 500,
            'purpose': 'No budget attached',
            'idempotency_key': 'test-missing-budget',
        })
        with self.assertRaises(UserError):
            missing.action_submit()
        small = self.env['nexora.project.budget'].with_company(self.company).create({
            'name': 'Tight envelope',
            'project_id': self.project.id,
            'company_id': self.company.id,
            'capital_limit': 500,
            'line_ids': [Command.create({
                'name': 'Tiny',
                'category': 'capex',
                'planned_amount': 500,
            })],
        })
        small.with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).action_confirm()
        over = self.env['nexora.capital.request'].with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).create({
            'project_id': self.project.id,
            'budget_id': small.id,
            'company_id': self.company.id,
            'amount': 800,
            'purpose': 'Over the envelope',
            'idempotency_key': 'test-over-budget',
        })
        with self.assertRaises(UserError):
            over.action_submit()

    def test_other_entity_cannot_read(self):
        request = self._request(1000, 'Hidden from the other entity', 'test-entity')
        found = self.env['nexora.capital.request'].with_user(self.pm_b).with_context(allowed_company_ids=self.pm_b.company_ids.ids).search([
            ('id', '=', request.id),
        ])
        self.assertFalse(found)
        with self.assertRaises(AccessError):
            request.with_user(self.pm_b).with_context(allowed_company_ids=self.pm_b.company_ids.ids).read(['name'])
        visible = request.with_user(self.board).with_context(allowed_company_ids=self.board.company_ids.ids).read(['name'])
        self.assertEqual(visible[0]['name'], request.name)

    def test_outsider_has_no_model_access(self):
        with self.assertRaises(AccessError):
            self.env['nexora.capital.request'].with_user(self.outsider).with_context(allowed_company_ids=self.outsider.company_ids.ids).search([])

    def test_audit_log_is_immutable_even_for_superuser(self):
        request = self._request(1000, 'Audit me', 'test-audit')
        request.action_submit()
        log = self._logs(request, 'submit')
        with self.assertRaises(UserError):
            log.sudo().write({'detail': 'tampered'})
        with self.assertRaises(UserError):
            log.sudo().unlink()

    def test_agent_cannot_operate_capital_but_can_draft(self):
        with self.assertRaises(AccessError):
            self.env['nexora.capital.request'].with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).create({
                'project_id': self.project.id,
                'budget_id': self.budget.id,
                'company_id': self.company.id,
                'amount': 1000,
                'purpose': 'Agent should not create this',
            })
        request = self._request(1000, 'Human request', 'test-ai-boundary')
        request.action_submit()
        with self.assertRaises(AccessError):
            request.with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).action_approve()
        with self.assertRaises(AccessError):
            request.with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).action_reject('no')
        request.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_approve()
        with self.assertRaises(AccessError):
            request.with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).action_record_disbursement()
        proposal = self.env['nexora.ai.proposal'].with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).create({
            'name': 'Hold the facade package',
            'question': 'Should we commit the facade package?',
            'body': 'Verified cost is inside the envelope. A person still has to decide.',
            'company_id': self.company.id,
            'project_id': self.project.id,
            'capital_request_id': request.id,
            'state': 'reviewed',
        })
        self.assertEqual(proposal.state, 'draft')
        with self.assertRaises(AccessError):
            proposal.with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).write({'state': 'reviewed', 'body': 'changed'})
        with self.assertRaises(AccessError):
            proposal.with_user(self.ai).with_context(allowed_company_ids=self.ai.company_ids.ids).action_mark_reviewed()
        proposal.with_user(self.cfo).with_context(allowed_company_ids=self.cfo.company_ids.ids).action_mark_reviewed()
        self.assertEqual(proposal.state, 'reviewed')
        self.assertTrue(self.env['nexora.audit.log'].search([
            ('model_name', '=', 'nexora.ai.proposal'),
            ('res_id', '=', proposal.id),
            ('action', '=', 'proposal'),
        ]))

    def test_dashboard_menu_opens_the_readers_company_dashboard(self):
        dashboards = self.env['nexora.executive.dashboard'].create([
            {'name': 'Test Lumen dashboard', 'company_id': self.company.id},
            {'name': 'Test Other dashboard', 'company_id': self.other.id},
        ])
        dashboard_by_company = {dashboard.company_id: dashboard for dashboard in dashboards}
        menu_action = self.env.ref('nexora_capital.menu_nexora_dashboard').action

        for user in (self.board, self.cfo, self.ceo, self.pm_b):
            with self.subTest(user=user.login):
                action = menu_action.with_user(user).with_context(
                    allowed_company_ids=user.company_ids.ids,
                ).run()
                self.assertEqual(action['res_model'], 'nexora.executive.dashboard')
                self.assertEqual(action['res_id'], dashboard_by_company[user.company_id].id)

    def test_dashboard_menu_rejects_users_without_reader_role(self):
        menu_action = self.env.ref('nexora_capital.menu_nexora_dashboard').action

        for user in (self.ai, self.outsider):
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                menu_action.with_user(user).with_context(
                    allowed_company_ids=user.company_ids.ids,
                ).run()

    def test_dashboard_uses_verified_sources_only(self):
        self.env['nexora.source.entry'].with_user(self.finance).with_context(allowed_company_ids=self.finance.company_ids.ids).create({
            'name': 'Verified invoice',
            'project_id': self.project.id,
            'company_id': self.company.id,
            'entry_type': 'revenue',
            'amount': 100,
            'source_kind': 'invoice',
            'source_ref': 'INV-TEST',
            'verified': True,
        })
        self.env['nexora.source.entry'].with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).create({
            'name': 'Unverified note',
            'project_id': self.project.id,
            'company_id': self.company.id,
            'entry_type': 'revenue',
            'amount': 999,
            'source_kind': 'manual',
            'verified': False,
        })
        with self.assertRaises(UserError):
            self.env['nexora.source.entry'].with_user(self.pm).with_context(allowed_company_ids=self.pm.company_ids.ids).create({
                'name': 'PM cannot verify',
                'project_id': self.project.id,
                'company_id': self.company.id,
                'entry_type': 'cost',
                'amount': 10,
                'source_kind': 'manual',
                'verified': True,
            })
        dashboard = self.env['nexora.executive.dashboard'].create({
            'name': 'Test dashboard',
            'company_id': self.company.id,
        })
        dashboard.invalidate_recordset()
        self.assertEqual(dashboard.verified_revenue, 100)
        self.assertGreaterEqual(dashboard.unverified_entry_count, 1)
        self.assertIn('verified', dashboard.source_note.lower())

    def test_missing_authority_matrix_blocks_submit(self):
        bare = self.env['res.company'].create({
            'name': 'Entity without a matrix',
            'currency_id': self.env.ref('base.USD').id,
        })
        manager = self._make_user('pm.bare.nexora@example.com', bare, [self.group_pm])
        partner = self.env['res.partner'].create({
            'name': 'Bare Customer',
            'company_id': bare.id,
        })
        project = self.env['project.project'].with_company(bare).create({
            'name': 'Bare project',
            'partner_id': partner.id,
            'company_id': bare.id,
            'privacy_visibility': 'followers',
        })
        budget = self.env['nexora.project.budget'].with_company(bare).create({
            'name': 'Bare budget',
            'project_id': project.id,
            'company_id': bare.id,
            'capital_limit': 1000,
            'line_ids': [Command.create({
                'name': 'Works',
                'category': 'capex',
                'planned_amount': 1000,
            })],
        })
        budget.with_user(manager).with_context(allowed_company_ids=manager.company_ids.ids).action_confirm()
        request = self.env['nexora.capital.request'].with_user(manager).with_context(allowed_company_ids=manager.company_ids.ids).create({
            'project_id': project.id,
            'budget_id': budget.id,
            'company_id': bare.id,
            'amount': 100,
            'purpose': 'Needs a matrix',
            'idempotency_key': 'test-no-matrix',
        })
        with self.assertRaises(UserError):
            request.action_submit()

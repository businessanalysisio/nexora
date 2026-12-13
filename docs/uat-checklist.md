# UAT checklist

Each MVP acceptance line from the brief, and how this build demonstrates it. "Test" means `./scripts/test.sh`. "UI" means a sample login at http://localhost:8069.

| Acceptance criterion | How it is demonstrated |
| --- | --- |
| Users only see permitted data | Record rules on every Nexora model. Test `test_other_entity_cannot_read`: Ellis Ward's company cannot read a Lumenforge request; the board reader can. Test `test_outsider_has_no_model_access`. Live test: the agent user sees Harborlight Retrofit and does not see Pike Market Hall. UI: sign in as `ellis.ward@bramblepike.example` / `nexora-demo` and confirm Lumenforge projects are absent. |
| Create a customer, a contract and a project | Sample seed creates Copperline Studio, a sales order flagged as a contract, and Harborlight Retrofit. UI: Nexora → Customers, Contracts, Projects as `priya.dal@lumenforge.example`. |
| Attach a budget to a project | `nexora.project.budget` on Harborlight, confirmed, capital envelope 120,000. UI: Delivery → Budgets, or the Nexora tab on the project. |
| Create and submit a capital request | Test `test_submit_approve_and_audit`. UI: Capital → Requests as Priya. Survey and scaffolding package is already submitted. |
| An authorised approver approves or rejects | Test `test_submit_approve_and_audit` and `test_large_request_needs_two_levels`. UI: sign in as `marco.est@lumenforge.example`, open Survey and scaffolding package, Approve. Reject is on the same form and requires a reason. The facade package stays submitted after the CFO and waits for `gia.lang@lumenforge.example`. |
| Every decision is logged and linked to its record | `nexora.audit.log` rows store model, record id, actor and detail. Test `test_submit_approve_and_audit` and `test_audit_log_is_immutable_even_for_superuser`. UI: Governance → Audit log. The request chatter also gets a note. |
| The dashboard shows data from defined sources | Dashboard fields say they come from verified `nexora.source.entry` rows and from capital requests. Test `test_dashboard_uses_verified_sources_only` (verified 100 counted, unverified 999 excluded). UI: Dashboard as Gia Lang. The source note is on the form. Harborlight shows verified revenue 60,000 and an unverified accrual that is counted only in the unverified total. |
| An agent can read permitted data and create a draft, and cannot approve or disburse | MCP/REST allowlist. Tests in `services/mcp/tests` refuse approve, disburse, pay, SQL, extra fields and foreign companies, and prove idempotent draft create. Odoo test `test_agent_cannot_operate_capital_but_can_draft`. Live test calls `action_approve`, `write(state)` and disbursement `create` as the agent user and expects a fault, then posts a draft proposal. UI: Capital → Draft proposals. The form states that marking a proposal reviewed does not approve capital. |
| Missing data is handled | Test `test_missing_budget_and_over_envelope` and `test_missing_authority_matrix_blocks_submit`. Reconciliation without a source reference or source amount raises a user error (`test_finance_disburses_and_reconciles`). Dashboard counts projects with no verified sources. |
| Duplicate requests are handled | Unique idempotency key per entity (`test_duplicate_idempotency_key`). A second open request with the same project, amount and purpose is refused (`test_duplicate_open_request_is_blocked`). Repeating a proposal key returns the existing draft. |
| Unauthorised access is handled | Tests above, plus direct `state` writes refused (`test_direct_state_write_is_refused`), requester cannot approve (`test_requester_cannot_approve`), approver cannot disburse (`test_approver_cannot_also_disburse`), and HTTP calls without the bearer token return 401. |

## NFR spot checks

| NFR | Where |
| --- | --- |
| NFR-01 role and entity access | Groups in `security/security.xml`, rules in `security/ir.access.csv`, tests above |
| NFR-02 encryption in transit and at rest | Documented in the threat model. Not enabled inside this local compose file |
| NFR-03 audit log of key transactions | `nexora.audit.log` |
| NFR-04 duplicate transactions | Idempotency keys and the open-request check |
| NFR-05 backup and restore | `scripts/backup.sh`, `scripts/restore.sh`, [backup-restore.md](backup-restore.md) |
| NFR-06 extensible modules | Addon depends on standard apps and adds its own models |
| NFR-07 integration errors | Agent service returns 401, 400, 403, 429 and `/ready` returns 503 when Odoo auth fails. Odoo workflow raises `UserError` or `AccessError` with a reason |
| NFR-08 agent cannot execute capital transactions | Allowlist, ACLs, live test |
| NFR-09 source verification | `verified` flag, finance-only, dashboard filter |
| NFR-10 desktop and tablet | Odoo backend responsive layout. No separate front end |

FR-15 shareholder register is Could and is not built.

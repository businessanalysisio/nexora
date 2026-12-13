# Module boundaries

Standard Odoo apps own the operational record. `nexora_capital` owns only the capital-control workflow those apps do not provide.

| Concern | Where it lives | Why |
| --- | --- | --- |
| Legal entity | `res.company` | Multi-company is the portable way to separate entities. Parent/child companies stay available. |
| People and access | `res.users` and Nexora groups | Roles are Odoo groups. Record rules use `company_ids`. |
| Organisation units | `nexora.org.unit` | A thin tree of teams. The HR app implies employees and is out of this MVP. |
| Customers | `res.partner` | Standard contacts. |
| Pipeline | `crm.lead` | Standard CRM. |
| Contracts | `sale.order` plus a few Nexora fields | A sales order is the commercial document in Community. Subscription contracts and tax localisation are not confirmed. |
| Projects and tasks | `project.project`, `project.task` | Standard project app. |
| Project budget and capital envelope | `nexora.project.budget` | Standard accounting budgets depend on a chart of accounts the owner has not chosen. |
| Source facts | `nexora.source.entry` | Each figure names a source and a verified flag. Dashboard totals ignore unverified rows. |
| Authority matrix | `nexora.authority.rule` | Amount thresholds per entity and role. Sample numbers are not a delegation of authority. |
| Capital request and steps | `nexora.capital.request`, `nexora.approval.step` | State changes only inside workflow methods. Direct `write` of `state` is refused. |
| Disbursement and reconciliation | `nexora.disbursement` | A record of a decision finance already made. It does not send a payment. |
| Audit log | `nexora.audit.log` | Append-only, including for the superuser. |
| Draft proposals | `nexora.ai.proposal` | Draft, reviewed, archived. None of those states approve capital. |
| Executive dashboard | `nexora.executive.dashboard` | Computed from the models above, per legal entity, with a source note on every screen. |
| Agent access | `services/mcp` | REST and MCP. One Odoo user. Read tools plus `create_draft_proposal`. |

Installing Sales also installs Community accounting modules because that is how Odoo wires `sale`. No country chart is loaded. Statutory invoicing waits on the localisation decision in [open questions](open-questions.md).

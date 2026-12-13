# Threat model

## Assets

Capital requests, approval decisions, disbursement records, source entries, contracts, the audit log, and the agent user's credential.

## Actors

Employees in one role (reader, project manager, finance, approver, executive), a system administrator, an AI agent client, and anyone who can reach the published ports.

## Boundaries

- Browser to Odoo. Session of a human user. Groups and record rules.
- Agent client to the agent service. Bearer token.
- Agent service to Odoo. One XML-RPC user, method allowlist, fixed fields, no caller-supplied domain or context.

## Controls

| Threat | Control |
| --- | --- |
| User reads another legal entity | Global `ir.access` domain `company_id in company_ids` |
| Project manager approves their own request | Workflow refuses the requester, and the PM group has no approver role |
| Approver records the disbursement | Finance role required, and the approver of that request is refused |
| Agent approves, pays or disburses | No such tool. Odoo AI group is read-only on capital records and cannot create disbursements. `create` forces proposal state `draft`. `write` by the agent on a proposal is refused |
| Direct RPC sets `state = approved` | `write` refuses `state` unless the call is server-side superuser inside a workflow method that already checked the human |
| Duplicate capital request or proposal | Idempotency key unique per entity, plus a block on a second open request with the same project, amount and purpose |
| Audit tampering | `write`, `unlink` and `copy` raise, including for the superuser |
| Agent asks for extra fields or a raw query | Gateway rejects methods other than `search_read` and proposal `create`, rejects unknown kwargs, and clamps fields |
| Agent floods Odoo | Rate limit and a 50-row cap |
| Dashboard treats an unverified number as fact | Totals require `verified`. Only finance can set that flag |

## Encryption

NFR-02 asks for encryption in transit and at rest.

In transit, production should terminate TLS on a reverse proxy in front of 8069 and 8080, and should set Postgres `sslmode` if the database is not on a private network. This compose file uses HTTP on localhost and an unencrypted Docker network so the demo starts with one command. That is not a production control.

At rest, production should use disk encryption on the host volumes (database and filestore) or a managed Postgres offering that encrypts storage. The demo does not enable disk encryption. Odoo stores passwords hashed. The bearer token and demo passwords live in the environment, not in committed secrets. `.env.example` holds the demo values on purpose.

## Backup

See [backup-restore.md](backup-restore.md). The scripts dump Postgres in custom format and archive the filestore. They do not encrypt the dump. Store dumps where the operations owner says to store them.

## Residual risk

- Demo passwords are shared and documented. Change them before any shared environment.
- The administrator can edit configuration and, as a normal Odoo admin, has wide standard-app rights. Capital state changes still go through the workflow.
- The agent user is an internal user. Standard Odoo gives internal users a baseline (for example reading shared contacts). Capital mutations are denied. Tightening the baseline further is open.
- One shared agent identity cannot express "this person may see only their projects" beyond the entity grant.
- Reconciliation records what finance typed as the source amount. It does not pull a bank feed.
- There is no SSO, no WAF, and no secret manager.

## Out of scope

Bank payment files, payroll, a statutory ledger, penetration testing, and multi-region hosting.

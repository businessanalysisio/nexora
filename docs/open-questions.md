# Open questions for the owner

These were called out in the 19/10/2026 deployment proposal and are still open. Nothing in the demo treats them as decided.

1. Odoo version and edition. The demo pins Community `20.0-20261203`. Enterprise, Odoo.sh, or an older Community line are all possible. See ADR 001.
2. Hosting. The demo is Docker Compose on one machine. Cloud, self-hosted or Odoo.sh is not chosen. See ADR 002.
3. Country and accounting or tax localisation. No chart of accounts is loaded. Source entries stand in for confirmed financial facts.
4. Source systems to connect, their owners, and the reconciliation rule for each. The demo stores a source reference. It does not pull a bank, an ERP or a spreadsheet.
5. How many legal entities and users, and whether a holding company consolidates them.
6. The real authority matrix: roles, amount thresholds, currency, and what happens when a person is on leave.
7. Whether the person who approves may also record the disbursement in a small team. The demo forbids that.
8. Security bar: SSO, retention of the audit log, disk encryption, TLS termination, and where backups live.
9. Budget for the MVP versus the later integration phase.
10. Whether the agent should act as the signed-in person or stay one shared low-privilege user. The demo uses one user.
11. Whether FR-15, the shareholder register, is in scope. It is not built.
12. Whether draft proposals should be produced by a named model, and which one, under whose account. The demo returns a deterministic risk summary and stores text a client sends. It does not call an LLM.
13. Currency. Sample companies prefer USD. Multi-currency is not designed.
14. Whether sample data may be installed only when a flag is set. Today the first install of the addon seeds the fictional companies.

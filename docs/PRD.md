# Nexora Product Requirements Document (PRD)

**Document ID:** NEX-PRD-001  
**Version:** 1.0  
**Status:** Product baseline for review  
**Date:** 31 December 2026  
**Product:** Nexora — Capital OS  
**Repository:** https://github.com/businessanalysisio/nexora  
**Primary platform:** Odoo Community 20 + `nexora_capital` + Agent REST/MCP service

---

## 1. Executive Summary

Nexora is a governance-first enterprise management product whose MVP is centred on **Capital OS**. It provides a controlled operating layer for legal entities, customers, commercial contracts, projects, budgets, capital requests, approval decisions, disbursement records, reconciliation evidence, and management visibility.

Odoo Community is the authoritative **system of record**. The `nexora_capital` addon supplies capital-control workflows that are not provided as a single end-to-end capability by the standard Odoo apps. A separately deployed Agent REST/MCP service gives approved AI Agent clients a narrow, auditable interface to read permitted business data and create draft proposals.

The product's defining principle is:

> **AI may observe, analyse and propose. Only authorised people may decide and execute financial actions.**

An AI Agent must not approve or reject capital requests, record disbursements, initiate payments, alter approval state, bypass entity access, or execute arbitrary SQL. Financial authority remains in Odoo's human-controlled workflow.

The current repository describes a runnable local MVP using Docker Compose and fictional sample data. This PRD distinguishes that demonstrable baseline from future product requirements and unresolved operating decisions. Production deployment, real delegation of authority, accounting localisation, multi-currency behaviour, identity lifecycle, and external financial integrations are not assumed to be solved by the demo.

## 2. Product Context and Problem Statement

### 2.1 Problem

Growing multi-project organisations need to coordinate commercial commitments, project budgets, capital requests, approval authority, disbursement evidence and management reporting. When these controls are split across spreadsheets, messages and disconnected applications, common failure modes include:

- Requests being made without a confirmed budget or source evidence.
- Approval authority being unclear or applied inconsistently.
- A requester or approver also carrying out a conflicting downstream action.
- Data from one legal entity being visible to an unauthorised user in another entity.
- Management dashboards presenting unverified figures as confirmed facts.
- AI assistants being granted broad access or action capabilities that exceed their proper role.
- Inability to reconstruct who did what, when, under which authority and on what evidence.

### 2.2 Product response

Nexora provides a governed workflow on top of an established ERP record system. It separates the business record, decision workflow, agent interface and human execution responsibilities.

### 2.3 Product positioning

**Nexora Capital OS** is a governance and decision-control layer for organisations managing multiple entities, projects and capital commitments. It is not a replacement for a statutory accounting system, treasury platform or banking channel.

## 3. Vision, Principles and Value Proposition

### 3.1 Vision

Make capital decisions traceable, controlled and evidence-led across entities and projects, while allowing AI to improve the speed and quality of analysis without transferring financial authority to software agents.

### 3.2 Product principles

1. **Human authority:** approval, rejection, disbursement and payment-related execution stay with authorised humans.
2. **System of record:** Odoo owns operational and financial-control records; external agents do not become a competing source of truth.
3. **Least privilege:** every user, service and agent receives only the minimum permissions required.
4. **Entity isolation:** users see only the legal entities explicitly assigned to them, subject to an authorised administration exception.
5. **Separation of duties:** requesting, approving and recording disbursement are separated by policy.
6. **Evidence before reporting:** unverified source figures are not included in confirmed dashboard totals.
7. **Immutable audit:** important decisions and control events are appended to an audit history that cannot be edited or deleted through ordinary application operations.
8. **Deterministic controls:** policy checks, threshold routing, duplicate prevention and variance calculations are explicit and testable.
9. **Idempotent integrations:** safe retries must not silently create duplicate proposals or transactions.
10. **Incremental modularity:** standard Odoo apps own standard records; Nexora addons own only Nexora-specific control logic.

### 3.3 Value proposition

| Stakeholder | Value |
|---|---|
| Board and executives | A consolidated, entity-aware view of capital commitments, approvals, risks and verified source figures. |
| CEO / delegated executive | Consistent escalation of requests that exceed configured authority thresholds. |
| CFO / finance leadership | Traceable approval controls, budget discipline and reconciled disbursement evidence. |
| Project managers | One structured flow from project and budget context to a capital request and decision. |
| Finance operations | Controlled recording and reconciliation of disbursement evidence without implying an automated bank transfer. |
| Business analysts / auditors | Read-only access to controlled data, decision history and evidence references. |
| AI Agents | A restricted interface for retrieving approved information and preparing draft proposals, without transaction authority. |
| Administrators | Configurable entity access, roles, authority rules and operational controls. |

## 4. Goals, Success Measures and Non-Goals

### 4.1 MVP goals

- Standardise the lifecycle for project budgets and capital requests.
- Enforce configurable, entity-specific authority rules and approval sequences.
- Enforce separation of duties between requester, approver and disbursement recorder.
- Isolate data between legal entities.
- Expose a narrow REST and MCP interface for permitted reads and draft proposal creation.
- Preserve immutable audit evidence for key control events.
- Exclude unverified source entries from confirmed dashboard totals.
- Provide reliable backup and restore procedures for the database and Odoo filestore.
- Provide repeatable automated tests covering business controls, agent boundaries and live integration behaviour.

### 4.2 Success measures

The MVP is accepted when the following are demonstrated in an isolated test environment:

| Measure | MVP target / acceptance evidence |
|---|---|
| Entity isolation | 100% of defined cross-entity access tests deny unauthorised records. |
| Approval routing | All configured approval steps are created in the correct sequence for tested thresholds. |
| Separation of duties | Requesters cannot approve their own request; an approver cannot record the disbursement for the same request. |
| Agent action boundary | All tests for agent approval, rejection, payment, disbursement, direct state mutation and SQL access are denied. |
| Agent read scope | Agent read operations return only permitted fields and rows within configured entity scope. |
| Idempotency | Repeating a draft-creation request with the same key returns the original proposal rather than creating a duplicate. |
| Audit integrity | Update, delete and copy attempts against audit records are refused, including through elevated application operations covered by tests. |
| Dashboard evidence | Unverified source entries are excluded from confirmed totals. |
| Testability | `./scripts/test.sh` completes the agent, Odoo and live-check suites successfully in the supported environment. |
| Recoverability | A documented backup and restore exercise restores database and filestore as a consistent pair. |

Targets above are MVP acceptance criteria, not claims of production service-level performance.

### 4.3 Non-goals / Out of scope for MVP

- Automated bank transfers, payment initiation or bank connectivity.
- AI approval, rejection, payment, disbursement or authority delegation.
- Replacing the organisation's full accounting or statutory ledger system.
- Country-specific chart of accounts, tax filing or statutory invoicing before localisation is decided.
- Securities issuance, equity issuance, IPO processes, portfolio management or shareholder register (the repository identifies FR-15 as Could / not built).
- Automated bank-feed matching or external source-system reconciliation.
- Calling an LLM inside the deterministic analysis tools.
- Payroll, HR employee lifecycle, procurement suite, inventory, or full treasury management.
- Multi-region, high-availability production infrastructure in the local MVP.
- A standalone mobile application; the MVP uses the Odoo responsive backend.
- A separate Nexora consulting CRM, sales pipeline or service-delivery suite unless explicitly approved as a later product scope.

## 5. Users, Personas and Access Model

### 5.1 MVP personas and sample access

The repository's sample environment defines the following fictional users. Their credentials are for local demonstration only.

| Persona | Sample login | Legal entity | MVP permissions and constraints |
|---|---|---|---|
| CEO | `gia.lang@lumenforge.example` | Lumenforge Holdings | Executive approval step for requests above the configured sample threshold; executive dashboard. |
| CFO | `marco.est@lumenforge.example` | Lumenforge Holdings | First approval step; cannot disburse a request they approved. |
| Project manager | `priya.dal@lumenforge.example` | Lumenforge Holdings | Customers, contracts, projects, budgets and request submission. |
| Finance | `nora.kim@lumenforge.example` | Lumenforge Holdings | Record disbursements and reconcile to source references; cannot approve unless separately granted by policy (not part of sample role). |
| Board reader | `board.reader@lumenforge.example` | Lumenforge Holdings | Read-only access to permitted information. |
| Business analyst | `bao.an@lumenforge.example` | Lumenforge Holdings | Read-only access to permitted information. |
| Other-entity PM | `ellis.ward@bramblepike.example` | Bramble and Pike | Access only to assigned legal entity records. |
| AI Agent | `agent.reader@lumenforge.example` | Lumenforge Holdings | Read permitted data and create draft proposals only. |
| Administrator | `admin` | Both sample entities | Configure system, users, entity memberships and authority matrix. |

**Demo credentials:** sample users use `nexora-demo`; administrator uses `admin`. Override `NEXORA_DEMO_PASSWORD` before first initialisation. These credentials must never be used in a shared or production environment.

### 5.2 RBAC and entity scope

Access is the intersection of:

- User role/group permissions.
- User's permitted legal entity membership.
- Record-level rules.
- The operation's business-state constraints.
- Any explicit workflow authority rule.

Being a member of a role does not bypass entity scope or workflow checks. Administrator cross-entity access is an explicit configured exception and must remain auditable.

### 5.3 Separation-of-duties matrix

| Action | Project manager | CFO / approver | CEO / executive | Finance | Board / BA | AI Agent | Administrator |
|---|---:|---:|---:|---:|---:|---:|---:|
| Read permitted records | Yes | Yes | Yes | Yes | Yes | Scoped | Configured |
| Create/update project context | Yes | No by default | No by default | No by default | No | No | Configured |
| Create/submit capital request | Yes | No by default | No by default | No by default | No | No | Configured |
| Approve assigned step | No | Yes, when routed | Yes, when routed | No by default | No | Never | Only through an explicitly authorised human workflow |
| Reject assigned step | No | Yes, when routed | Yes, when routed | No by default | No | Never | Only through an explicitly authorised human workflow |
| Record disbursement | No | No for own approval | No for own approval | Yes, subject to SoD | No | Never | No implicit bypass |
| Reconcile evidence | No | No by default | No by default | Yes | No | Never | Configured |
| Create AI draft proposal | No | No | No | No | No | Yes | Configured |
| Execute SQL / direct database query | No | No | No | No | No | Never | Operational access outside product UI only under infrastructure controls |

The table expresses the intended MVP policy. Exact combined-role behaviour and emergency access procedures must be defined before production.

## 6. Product Scope and Capability Map

### 6.1 MVP capability areas

1. **Entity and access administration**
2. **Commercial and project context** — customers, contracts, projects and teams.
3. **Budget and capital envelope management**
4. **Capital request lifecycle**
5. **Authority matrix and multi-level approval**
6. **Disbursement recording and evidence reconciliation**
7. **Audit and governance**
8. **Executive dashboard and source verification**
9. **Agent REST API and MCP interface**
10. **Backup, restore and environment operations**

### 6.2 System boundary

| Capability | System / component of record |
|---|---|
| Legal entity and users | Odoo `res.company`, `res.users`, Nexora access groups |
| Customers and CRM | Odoo Contacts / CRM |
| Commercial contracts | Odoo Sales (`sale.order`) with Nexora contract linkage |
| Projects and tasks | Odoo Project |
| Budgets and capital envelope | `nexora_capital` |
| Source facts and verification | `nexora.source.entry` |
| Authority rules | `nexora.authority.rule` |
| Requests and approval steps | `nexora.capital.request`, `nexora.approval.step` |
| Disbursement and reconciliation | `nexora.disbursement` |
| Audit | `nexora.audit.log` |
| Agent proposals | `nexora.ai.proposal` |
| Agent API | `services/mcp` |
| Database and attachments | PostgreSQL and Odoo filestore |

## 7. End-to-End Business Workflows

### 7.1 Project and budget setup

1. A permitted project manager creates or selects a customer.
2. A commercial contract / sales order is recorded and linked to the customer and, where applicable, the project.
3. A project is created with an owning legal entity.
4. A project budget and capital envelope are defined.
5. Source entries are added with source reference, amount, currency, period and verification status.
6. Only an authorised finance user can mark a source entry verified.
7. The project becomes eligible for capital requests only when its required budget and controls are confirmed.

### 7.2 Capital request submission

1. Project manager creates a draft request against a project and budget.
2. User enters amount, currency, purpose, requested date, supporting details and evidence references.
3. System validates positive amount, required information, project/entity match, budget confirmation, remaining envelope, duplicates and applicable authority rules.
4. On success, request transitions to `submitted`.
5. System creates approval steps in configured sequence and appends an audit event.
6. If validation fails, system blocks submission and explains the specific reason.

### 7.3 Approval and rejection

1. The current assigned approver receives the request in their approval queue.
2. Approver reviews project, budget, amount, source evidence, risk and prior decisions.
3. Approver may approve or reject with a reason.
4. Approval advances to the next required step; final approval transitions the request to `approved`.
5. Rejection transitions to `rejected` and captures rationale.
6. A rejected request may return to `draft` only through the defined workflow and with history preserved.
7. The requester cannot approve their own request.
8. Direct writes to state are blocked; only validated workflow methods can transition state.

### 7.4 Disbursement recording

1. Finance opens a fully approved request.
2. System checks that the actor has finance permission and is neither requester nor an approver for that request.
3. Finance records disbursement amount, date, currency, payment/reference identifier and evidence.
4. System records the disbursement event and audit history.
5. This action records that finance has executed or observed an external action; it does **not** initiate a bank transfer.

### 7.5 Reconciliation

1. Finance selects a disbursement and provides a source reference and actual source amount.
2. System compares requested/approved/disbursed/source amounts according to the configured reconciliation rule.
3. Matching values allow transition to `reconciled`.
4. Differences create a `variance` state on the disbursement and retain the request in `disbursed`.
5. Variance reason, evidence and follow-up remain visible for investigation.

### 7.6 AI-assisted analysis and draft proposals

1. Agent client authenticates to the Agent REST/MCP service.
2. Agent requests only allowlisted read tools and receives records within the configured entity and field scope.
3. Deterministic analysis tools may calculate variance and risk summaries over permitted rows.
4. Agent may submit a draft proposal with an idempotency key.
5. Service validates the payload and creates a draft proposal in Odoo.
6. Repeated requests with the same idempotency key return the existing proposal.
7. A human reviews, edits, archives or otherwise handles the proposal under the draft proposal lifecycle.
8. A proposal is not an approval and does not alter a capital request's state or authority workflow.

## 8. Functional Requirements

Priority definitions: **Must** = required for MVP acceptance; **Should** = important but may be staged; **Could** = optional future capability.

### FR-01 — Entity, user and role administration (Must)

- Maintain legal entities using Odoo `res.company`.
- Assign users to one or more permitted entities.
- Assign role groups for project management, approval, finance, read-only and agent capabilities.
- Enforce entity scope on all Nexora business models and API read operations.
- Provide an explicit, auditable administrator exception.
- Deny access by default when entity membership or required role is missing.

**Acceptance criteria**
- A Bramble and Pike user cannot read Lumenforge records through UI, RPC or Agent API.
- Changing a user's entity membership changes subsequent access according to the configured policy.
- Agent identity cannot inherit approver or finance permissions.
- Every Nexora model has an effective record-level entity rule.

### FR-02 — Customer, contract and project context (Must)

- Reuse Odoo Contacts for customers and partners.
- Reuse Odoo CRM for pipeline records.
- Reuse Odoo Sales for commercial orders/contracts, with Nexora-specific linkage only where required.
- Reuse Odoo Project for projects and tasks.
- Link records to the owning legal entity and relevant customer.
- Support navigation from project to its contract, budget, requests and source entries.

**Acceptance criteria**
- A permitted project manager can create and view a customer, commercial record and project.
- A project cannot be linked to a capital request belonging to another legal entity.
- Nexora must not create duplicate customer or project master data when standard Odoo models can be extended.

### FR-03 — Project budget and capital envelope (Must)

- Define budget by project and owning entity.
- Support budget amount, currency, period, status, owner, source and confirmation.
- Track committed, requested, approved, disbursed and available values as distinct measures.
- Prevent submission where the budget is unconfirmed or the requested amount exceeds remaining envelope.
- Preserve budget changes and their audit context.

**Acceptance criteria**
- Requests against missing, unconfirmed or exhausted budgets are blocked.
- Dashboard distinguishes approved commitments from actual recorded disbursement.
- Amount calculations are performed in the budget/request currency; cross-currency aggregation is blocked or explicitly converted using an approved rate source (production policy TBD).

### FR-04 — Capital request lifecycle (Must)

- Create, edit and save draft requests.
- Validate required information before submission.
- Generate a unique request reference.
- Link request to entity, project, budget, requester and evidence/source context.
- Support submit, approve, reject, return-to-draft, cancel, disbursed and reconciled transitions as permitted.
- Block direct state changes outside validated workflow methods.
- Prevent duplicate open requests for the same entity, project, amount and purpose under the configured duplicate rule.

**Acceptance criteria**
- Incomplete or invalid requests cannot be submitted.
- The system produces the expected state transitions and audit events.
- Duplicate idempotency keys are rejected or return the existing record according to endpoint contract.
- Duplicate open requests meeting the configured matching rule are blocked with a meaningful message.

### FR-05 — Authority matrix and approval routing (Must)

- Configure approval rules by entity, amount range, currency, role and sequence.
- Support one or multiple approval levels.
- Determine required approval steps at submission time and persist the routing decision.
- Enforce requester exclusion and current-step approver identity.
- Require a reason for rejection.
- Preserve the authority rule/version used for each decision.
- Provide an approval queue for each assigned approver.

**Illustrative sample rule:** requests above 50,000 require CFO first and CEO second. This is demo data only, not an approved real-world delegation of authority.

**Acceptance criteria**
- A request above the sample threshold creates CFO and CEO steps in order.
- CEO cannot complete the second step until the first step is approved.
- A person without the assigned role cannot approve the current step.
- The requester cannot approve their own request.
- Missing or ambiguous authority configuration blocks submission rather than silently bypassing approval.

### FR-06 — Separation of duties (Must)

- Prevent requester from approving their own request.
- Prevent an approver from recording disbursement of the same request.
- Require finance permission to record disbursement.
- Make role combination conflicts configurable and testable.
- Log attempted and successful sensitive actions where the application can observe them.
- Do not allow administrator status to silently bypass business workflow checks.

**Acceptance criteria**
- Automated tests prove requester/approver and approver/disbursement conflicts are blocked.
- An unauthorised actor cannot create a disbursement record through UI, RPC or agent gateway.
- Any future emergency override must be a separate, explicitly approved feature with dual control and audit evidence.

### FR-07 — Disbursement record and reconciliation (Must)

- Record disbursement details only after final request approval.
- Link each disbursement to its capital request.
- Capture date, amount, currency, source/reference identifier, evidence and recording user.
- Require source reference and source amount for reconciliation.
- Compare values and mark matched or variance.
- Preserve variance reason and evidence.

**Acceptance criteria**
- Unapproved requests cannot be disbursed.
- Requester and approver cannot record disbursement for the same request.
- Reconciliation without source reference or amount is rejected.
- Variance remains visible and is not silently marked reconciled.

### FR-08 — Source entries and verification (Must)

- Store source entries with entity, project, source type, source reference, date/period, amount, currency, verification status, verifier and verification timestamp.
- Restrict verification to authorised finance users.
- Retain unverified entries without treating them as confirmed facts.
- Preserve source references in dashboard and audit context.

**Acceptance criteria**
- Unverified source entries do not contribute to confirmed dashboard totals.
- Only authorised finance users can set or reverse verification status under the defined workflow.
- The system records who verified the source and when.

### FR-09 — Executive dashboard (Must)

- Provide an entity-scoped overview of projects, budget envelopes, requests, approval status, disbursements, reconciliation variances and source verification.
- Distinguish requested, approved, disbursed and reconciled values.
- Show source notes and data freshness/context.
- Exclude unverified entries from confirmed totals.
- Respect user entity scope and read permissions.

**Acceptance criteria**
- Board and executive users see only permitted entity data.
- Dashboard figures can be traced to underlying records.
- Test data with verified 100 and unverified 999 counts only 100 in the verified total.
- Dashboard does not describe a proposal, submitted request or approved request as an actual disbursement.

### FR-10 — Agent REST API (Must)

Expose the current MVP routes:

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| GET | `/health` | Process health probe | No auth; no business data |
| GET | `/ready` | Dependency/readiness probe | No auth; no business data |
| GET | `/api/projects` | Read permitted projects | Bearer token + Odoo agent scope |
| GET | `/api/dashboard` | Read permitted dashboard summary | Bearer token + Odoo agent scope |
| GET | `/api/tools` | Discover allowed agent tools | Bearer token |
| POST | `/api/proposals` | Create draft proposal | Bearer token + proposal constraints |

- Authenticate using a configurable bearer token.
- Validate payload schema and reject unknown fields.
- Clamp row counts and fields to an allowlist.
- Never accept caller-controlled SQL, unrestricted Odoo domains or arbitrary Odoo context.
- Apply request rate limiting and return consistent error responses.
- Require `idempotency_key` for API-created draft proposals.
- Keep health/readiness responses free of business data and secrets.

**Acceptance criteria**
- Missing/invalid bearer token returns 401.
- Authenticated but unauthorised operation returns 403.
- Invalid payload returns 400.
- Rate limit returns 429.
- Dependency unavailable causes readiness failure (503) without exposing credentials or business records.
- Repeated POST with the same idempotency key returns the same proposal identity.

### FR-11 — MCP streamable HTTP server (Must)

- Expose MCP streamable HTTP at `/mcp`.
- Use the same authentication and authorisation boundary as REST.
- Expose only approved read tools and `create_draft_proposal`.
- Do not expose approve, reject, pay, disburse, reconcile, direct state mutation or SQL tools.
- Return structured, bounded and entity-scoped results.
- Keep tool schemas explicit and versionable.

**Acceptance criteria**
- Tool discovery shows only the allowlisted tools.
- Calls for prohibited tools are unavailable or denied.
- Read tools cannot expand entity scope using caller-provided domains.
- Draft proposal creation cannot set proposal state to an approved/executed state.

### FR-12 — AI proposal lifecycle (Must)

- Store proposal title, body, creator identity, entity scope, idempotency key, timestamp, source references and status.
- Initial state must be `draft`.
- Allow human review and archive actions under defined permissions.
- A proposal must not mutate the linked capital request or authority workflow.
- Retain the distinction between AI-generated content, source records and human decisions.

**Acceptance criteria**
- Agent can create a draft proposal only.
- Agent cannot update or approve an existing proposal unless explicitly granted a future, separately reviewed capability.
- Review status on a proposal does not imply capital approval.
- Each proposal can be traced to its creator and idempotency key.

### FR-13 — Deterministic analysis tools (Must)

- Provide deterministic variance and risk summaries over permitted rows.
- Document the input fields, formulas, thresholds and output semantics.
- Do not call an LLM inside these deterministic tools.
- Expose source references and data limitations with results.
- Avoid presenting heuristic indicators as formal financial, legal or investment advice.

**Acceptance criteria**
- Identical inputs and configuration produce identical outputs.
- Out-of-scope rows are excluded before calculation.
- Unverified data is labelled and excluded from confirmed metrics.
- Formula tests cover boundary and missing-data cases.

### FR-14 — Audit log and governance (Must)

- Append audit records for request submission, approval, rejection, cancellation, disbursement, reconciliation, source verification, authority configuration and sensitive access-control changes.
- Record event type, model, record identifier, actor, timestamp and relevant details.
- Deny write, delete and copy operations on audit records through the application.
- Link audit entries to relevant business records.
- Ensure business workflow state and audit event are committed consistently.

**Acceptance criteria**
- Tests prove audit rows cannot be modified or deleted through application ORM methods, including superuser contexts covered by the test suite.
- Each critical workflow transition creates an audit event.
- Audit view is entity-scoped and read-only for non-administrative readers.
- Failed operations do not leave an apparently successful state transition without its required audit record.

### FR-15 — Backup and restore (Must)

- Back up PostgreSQL database and Odoo filestore as a coordinated pair.
- Provide scripts for backup and restore.
- Record backup timestamp and file names.
- Document restore procedure and destructive effects.
- Support local environment reset for disposable sample data.

**Acceptance criteria**
- Backup produces a database dump and filestore archive.
- Restore recreates a usable environment with matching attachments.
- Restore instructions identify that the target database is overwritten.
- Production backup encryption, offsite retention and point-in-time recovery remain hosting/security decisions.

### FR-16 — Operations and health monitoring (Should)

- Provide health and readiness probes.
- Log service errors without logging bearer tokens or sensitive payload fields.
- Provide actionable errors for Odoo connectivity, authentication failures, rate limits and invalid configuration.
- Document supported environment variables and deployment assumptions.

### FR-17 — Shareholder register and equity lifecycle (Could / excluded)

- Shareholder register, share issuance, IPO and investment portfolio functions are explicitly not part of this MVP.
- Any later introduction requires separate product discovery, legal review, data model and PRD amendment.

## 9. Non-Functional Requirements

### NFR-01 — Security and least privilege (Must)

- Odoo group ACLs and record rules are the enforcement layer for business records.
- Agent service uses a dedicated low-privilege Odoo identity.
- Agent service method allowlist is explicit and deny-by-default.
- Caller cannot supply arbitrary model names, methods, SQL, domains or contexts.
- Secrets are provided through environment/secret configuration, never committed as production credentials.
- Demo credentials must be changed before any shared deployment.

### NFR-02 — Transport and storage protection (Production requirement)

- Production traffic must use TLS at the ingress/reverse proxy for Odoo and Agent API.
- Database connections must be protected according to deployment topology.
- PostgreSQL must not be exposed directly to the public host/network.
- Database and filestore volumes must use host or managed-storage encryption at rest.
- Backup archives must be encrypted and stored under an approved retention/access policy.
- Local Docker Compose currently uses localhost HTTP and an internal Docker network; this is a demo setup, not evidence that production encryption is enabled.

### NFR-03 — Audit integrity (Must)

- Append-only audit records through application workflows.
- Consistent actor attribution and timestamps.
- No silent deletion or rewriting of decision history.
- Production hardening may require external immutable/WORM retention or independent log export; this is not claimed by the local demo.

### NFR-04 — Data integrity and idempotency (Must)

- Enforce uniqueness for entity-scoped idempotency keys.
- Avoid duplicate open capital requests under the configured matching rule.
- Use database constraints where appropriate, not only UI checks.
- Define transaction boundaries for workflow state changes and audit entries.

### NFR-05 — Availability and recoverability (Should)

- Deployable with Docker Compose for local MVP.
- Database and filestore backup/restore procedures documented.
- Production RPO/RTO targets are TBD and require business approval.
- No production availability percentage is asserted by the MVP.

### NFR-06 — Extensibility and modularity (Must)

- Standard Odoo apps own CRM, Sales, Projects and Contacts records.
- `nexora_capital` owns capital-control domain models and workflows.
- Agent service is separate from Odoo addon code and communicates through a constrained API.
- Changes to authority, agent policy or financial workflow must include tests and documentation updates.

### NFR-07 — API error handling (Must)

- Use consistent 400, 401, 403, 429 and 5xx behaviour.
- Do not expose stack traces, credentials or internal record data in external errors.
- Log correlation/request identifiers for troubleshooting.
- Readiness must represent dependency readiness, not merely process existence.

### NFR-08 — Agent non-execution boundary (Must)

- Agent cannot approve, reject, disburse, pay, reconcile or change capital workflow state.
- Agent cannot issue SQL or invoke arbitrary Odoo methods.
- Agent can create only a constrained draft proposal and read explicitly permitted data.
- Both the gateway and Odoo ACL/workflow must enforce the boundary; gateway-only enforcement is insufficient.

### NFR-09 — Verified source reporting (Must)

- Confirmed financial dashboards use verified source entries only.
- Unverified data may be shown separately as unverified, with clear labels.
- Every material aggregate must be traceable to underlying source records.

### NFR-10 — User experience (Should)

- Use the Odoo responsive backend for desktop and tablet.
- Make workflow status, current approver, next step, budget remaining, evidence and rejection/variance reasons visible.
- Provide actionable validation messages.
- Do not imply that recording a disbursement sends money.

## 10. Data Model and Domain Rules

### 10.1 Core records

| Record / model | Responsibility | Key relationships |
|---|---|---|
| `res.company` | Legal entity | Owns projects, budgets, requests, rules and source entries |
| `res.partner` | Customer / partner | Customer of commercial contract and project |
| `crm.lead` | CRM pipeline | Commercial opportunity context |
| `sale.order` | Commercial contract/order record | Customer; optional project linkage |
| `project.project` | Project | Entity, customer, budget, requests and source entries |
| `nexora.org.unit` | Lightweight organisation/team structure | Legal entity |
| `nexora.project.budget` | Project budget and capital envelope | Project, entity, budget lines |
| `nexora.source.entry` | Source fact and verification | Project, entity and source reference |
| `nexora.authority.rule` | Approval threshold and routing rule | Entity, role, sequence and currency |
| `nexora.capital.request` | Capital request | Project, budget, requester, approval steps, disbursement |
| `nexora.approval.step` | Individual approval step | Request, role and approver |
| `nexora.disbursement` | Recorded disbursement evidence | Request, finance user, source reference |
| `nexora.audit.log` | Immutable event history | Model/record, actor and event |
| `nexora.ai.proposal` | Agent-generated draft | Agent creator, entity and idempotency key |

### 10.2 Capital request state model

```text
draft
  -> submitted
      -> approved (only after all required approval steps)
          -> disbursed
              -> reconciled
              -> disbursement variance (request remains disbursed)
      -> rejected
          -> draft (controlled resubmission path)
      -> cancelled (where permitted)
```

State transitions must be implemented as explicit workflow methods with role, entity, state and separation-of-duties checks. Direct client/API writes to state fields are prohibited.

### 10.3 Proposal state model

```text
draft -> reviewed / archived
```

Proposal lifecycle is separate from capital request lifecycle. A reviewed proposal is not an approved financial request.

### 10.4 Idempotency

- Capital requests and draft proposals use entity-scoped idempotency keys where created through retryable integrations.
- Reusing a key for the same logical operation returns the original result.
- Reusing a key with incompatible payload must return a conflict/error and must not mutate the original record.
- Empty keys for manual UI drafts may remain null if that is the current model's behaviour.
- Idempotency retention and key rotation policy require production design.

### 10.5 Currency and precision

- The sample environment uses USD-preferred fictional companies.
- Multi-currency policy is undecided.
- Every monetary record must carry an explicit currency.
- The MVP must not sum unlike currencies as if they were the same.
- Production FX source, rate date, rounding and revaluation policy must be approved before multi-currency consolidation.

## 11. API and Integration Requirements

### 11.1 REST contract summary

Base URL in local demo: `http://localhost:8080`.

Authentication: `Authorization: Bearer <configured-token>`.

| Endpoint | Request / response constraints |
|---|---|
| `GET /health` | Process status only; no business data or secrets. |
| `GET /ready` | Dependency readiness only; no business data or secrets. |
| `GET /api/projects` | Bounded list of permitted project fields and rows. |
| `GET /api/dashboard` | Entity-scoped, permitted summary with verified-source semantics. |
| `GET /api/tools` | Allowlisted tool metadata only. |
| `POST /api/proposals` | Validated title/body/entity/source context and required idempotency key; creates draft only. |

### 11.2 MCP contract summary

Local demo endpoint: `http://localhost:8080/mcp`.

Transport: MCP streamable HTTP.

Permitted tool categories:
- Read permitted projects and operational context.
- Read scoped dashboard/summary data.
- Run deterministic analysis over permitted rows.
- Create a draft proposal.

Forbidden tool categories:
- Approve/reject requests.
- Record or initiate payment/disbursement.
- Reconcile financial transactions.
- Write workflow state.
- Execute SQL or arbitrary database commands.
- Invoke unrestricted Odoo methods.

### 11.3 Odoo integration boundary

- Agent service communicates with Odoo through a dedicated low-privilege user and restricted RPC method set.
- Service maps public API/MCP operations to fixed Odoo models, methods and fields.
- Service does not forward arbitrary caller domains or contexts.
- Odoo independently enforces access rules and state invariants.
- Service must use bounded queries, rate limiting and safe error mapping.

### 11.4 Token and secret lifecycle

Current demo uses a static bearer token configurable through environment variables. This is a demo mechanism only.

Before production:
- Replace shared static tokens with a managed identity strategy (OAuth2 client credentials, signed workload identity or an approved equivalent).
- Issue separate credentials per agent/client.
- Define expiry, rotation, revocation and emergency response.
- Store secrets in an approved secret manager.
- Avoid logging tokens or placing them in URLs.
- Define how agent access is attributed to a human or workload owner.

## 12. UX / Information Architecture

### 12.1 Primary navigation proposal

- **Overview**
  - Executive dashboard
  - My work / assigned approvals
- **Commercial**
  - Customers
  - CRM opportunities
  - Contracts
- **Delivery**
  - Projects
  - Tasks
  - Budgets
  - Source entries
- **Capital**
  - Requests
  - Approval queue
  - Disbursements
  - Reconciliation
  - AI draft proposals
- **Governance**
  - Authority matrix
  - Audit log
  - User and entity access (admin only)
- **System**
  - Integration status
  - Configuration (admin only)

Actual menu grouping should follow the installed addon and Odoo app conventions; this is the target information architecture, not a claim that every menu is currently implemented.

### 12.2 Key screens

1. **Executive dashboard:** verified actuals, budget envelope, request pipeline, approvals awaiting action, disbursement and reconciliation variance.
2. **Project 360:** customer, contract, tasks, budget, source entries, capital requests and audit timeline.
3. **Capital request form:** request details, budget remaining, validation, evidence, current state and approval history.
4. **Approval inbox:** pending steps, amount, entity, project, budget, source context, risk flags and decision rationale.
5. **Disbursement and reconciliation:** approved request, disbursement record, references, amounts and variance resolution.
6. **AI proposal review:** proposal content, creator, source references, timestamps and human review status.
7. **Governance console:** authority rules, access assignments and immutable audit history.

### 12.3 UX rules

- Clearly label sample/demo data.
- Display currency on every monetary amount.
- Display the owning legal entity on all capital records.
- Display source verification state near any aggregate derived from source entries.
- Make the current approval step explicit.
- Explain why an action is disabled or rejected.
- Use separate visual language for proposal, request, approval and disbursement.
- Never use language such as “AI approved” or “payment completed” when the system only generated a proposal or recorded a manual disbursement.

## 13. Reporting and KPI Definitions

| KPI | Definition |
|---|---|
| Total budget envelope | Sum of confirmed project budget envelopes, grouped by entity and currency. |
| Submitted requests | Sum/count of requests awaiting one or more approval decisions. |
| Approved commitments | Sum/count of requests at final approved state, not yet disbursed. |
| Recorded disbursements | Sum/count of disbursement records entered by finance. |
| Reconciled disbursements | Sum/count of disbursements with matched source evidence. |
| Reconciliation variance | Difference between recorded disbursement and source amount, shown with currency and rule. |
| Unverified source value | Sum of entries not yet verified; shown separately and excluded from confirmed totals. |
| Approval cycle time | Elapsed time from submission to final approval, with pause/working-hours policy TBD. |
| Budget utilisation | Approved commitment or disbursed amount divided by confirmed envelope; dashboard must state which basis is used. |
| Agent proposal conversion | Count of proposals reviewed/adopted by humans; must not be represented as an automated decision metric without defined semantics. |

All cross-entity consolidated figures require a defined FX policy. Until then, figures remain separated by currency.

## 14. Security, Privacy and Threat Controls

### 14.1 Assets

- Capital requests, budgets, approval decisions and disbursement records.
- Source entries and verification records.
- Contracts, project data and customer information.
- Audit events.
- Agent service credentials and Odoo agent-user credentials.
- Draft proposals and their source context.
- Database backups and filestore attachments.

### 14.2 Key threats and controls

| Threat | Required control |
|---|---|
| User reads another entity's records | Global entity record rules plus service-side scope; cross-entity tests. |
| Requester approves own request | Workflow-level requester exclusion. |
| Approver records own approved request disbursement | Separation-of-duties guard based on request approval history. |
| Agent approves or disburses | No tool, no ACL and workflow denial; test all routes. |
| Agent changes state through direct RPC | Deny state writes outside validated server-side workflow methods. |
| Agent accesses arbitrary data | Fixed method/model/field allowlist, no caller-supplied domain/context, bounded result set. |
| Duplicate draft requests | Entity-scoped idempotency key and deterministic retry contract. |
| Audit tampering | Append-only model protections and independent production retention strategy. |
| Unverified numbers reported as facts | Verification flag, finance-only control and verified-only totals. |
| Credential leakage | Secret manager, short-lived or rotatable credentials, redacted logs. |
| Excessive request volume | Rate limiting, bounded reads, timeout and readiness behaviour. |
| Backup theft or corruption | Encryption, access control, retention and restore exercises (production hardening). |

### 14.3 Local demo limitations

The repository threat model explicitly identifies demo limitations: shared demo passwords, static bearer token, localhost HTTP, no disk encryption configured by the Compose stack, unencrypted backup output, no SSO/WAF/secret manager, one shared agent identity and no bank-feed reconciliation. These must be treated as production readiness gaps, not accepted security controls.

## 15. Testing and Quality Strategy

### 15.1 Test layers

1. **Static checks:** Python syntax, XML validity, manifest/data references, CSV ACL scope and workflow definitions.
2. **Unit tests:** agent service auth, payload validation, allowlist, rate limiting, idempotency and deterministic analysis.
3. **Odoo model tests:** approval routing, state transitions, entity scope, separation of duties, budget controls, duplicate prevention and audit immutability.
4. **Integration tests:** Agent REST/MCP to Odoo with low-privilege agent credentials.
5. **Live checks:** health/readiness, auth failures, permitted read, draft creation and prohibited action attempts.
6. **Operational tests:** backup and restore with database and filestore.
7. **UAT:** persona-based workflow validation using fictional sample entities and data.

### 15.2 Required regression scenarios

- CFO then CEO approval for a request above the sample threshold.
- Single-step approval below the sample threshold where a matching rule exists.
- Missing authority rule blocks submission.
- Missing/unconfirmed budget blocks submission.
- Request over remaining envelope is blocked.
- Requester cannot approve their own request.
- Wrong-role user cannot approve.
- Approver cannot record disbursement on the same request.
- Finance cannot disburse before final approval.
- Reconciliation without source reference or source amount is blocked.
- Variance remains visible and does not silently reconcile.
- Cross-entity access denied across UI, ORM and agent gateway.
- Agent cannot approve, reject, pay, disburse, reconcile or modify capital state.
- Agent cannot execute SQL or arbitrary Odoo methods.
- Agent cannot request extra fields or broaden domains.
- Same idempotency key returns same proposal; conflicting payload is rejected.
- Audit events are generated and immutable.
- Dashboard ignores unverified source entries in confirmed totals.
- Readiness returns unavailable when required dependency authentication fails.

### 15.3 Test command

The documented repository command is:

```bash
./scripts/test.sh
```

The exact test composition and successful run must be checked against the target branch/commit. A PRD statement does not imply that tests have been executed in the current environment.

## 16. Deployment and Environments

### 16.1 Current local MVP

- Docker Compose starts PostgreSQL, Odoo and the Agent service.
- Odoo: `http://localhost:8069`.
- Agent REST/MCP: `http://localhost:8080`.
- PostgreSQL is not published to the host.
- First start installs required Odoo apps, addon and fictional sample data.
- Local deployment uses HTTP and demo secrets; it is not production-hardened.

### 16.2 Environment stages

| Environment | Purpose | Data | Minimum controls |
|---|---|---|---|
| Local development | Feature development and debugging | Synthetic data | Local-only ports, no real secrets |
| CI/test | Automated regression | Disposable synthetic database | Isolated runner, deterministic fixtures |
| UAT | Persona and process validation | Masked or synthetic data | Role review, protected credentials, TLS if shared |
| Production | Real business operation | Approved business data | SSO/identity, TLS, encrypted storage/backups, monitoring, retention, incident response and approved DoA |

### 16.3 Production deployment decisions required

- Cloud/self-hosted/Odoo.sh and hosting owner.
- Supported Odoo patch/version and upgrade policy.
- Database topology and managed service decision.
- TLS ingress and network segmentation.
- Secrets and identity management.
- Backup retention, encryption, offsite storage, RPO/RTO.
- Monitoring, alerting and incident response.
- Data residency, retention and deletion requirements.
- Country-specific tax/accounting localisation.

## 17. MVP Delivery Plan

The following is a dependency-based plan, not a date commitment.

| Workstream | Scope | Exit criteria |
|---|---|---|
| WP-01 Product and governance decisions | Entity structure, DoA, roles, currency, data owners and source verification policy | Approved decision log; unresolved items explicitly accepted as deferred |
| WP-02 Capital data foundation | Entity, customer, contract, project, budget and source entries | Master data and entity checks pass |
| WP-03 Capital workflow | Request, approval steps, rejection, disbursement record, reconciliation and audit | End-to-end workflow and SoD tests pass |
| WP-04 Dashboard and reporting | Verified-source metrics, pipeline, commitments and variance | KPI definitions approved; numbers trace to records |
| WP-05 Agent boundary | REST, MCP, low-privilege identity, tool allowlist, draft proposal and idempotency | Agent abuse/regression tests pass |
| WP-06 Security and operations | Token lifecycle design, deployment hardening, backup and restore | Security gaps documented; restore tested |
| WP-07 UAT and release | Persona-based UAT, training, known limitations and release notes | Product owner accepts UAT and release checklist |

### 17.1 Release gates

**Gate A — Functional MVP:** workflows and automated tests pass in isolated environment.

**Gate B — Controlled UAT:** named users validate workflows and sample authority rules; no real funds or production records are used unless separately approved.

**Gate C — Production readiness:** real DoA, identity, localisation, hosting, encryption, backups, monitoring, data governance and operational ownership are approved.

A successful local demo or CI run alone does not satisfy Gate C.

## 18. Risks, Assumptions and Open Questions

### 18.1 Key risks

| Risk | Impact | Mitigation / decision |
|---|---|---|
| Sample threshold mistaken for real DoA | Unauthorised financial commitment | Clearly label sample rules; require formal DoA approval before production. |
| Static shared token compromised | Unauthorised agent data access/draft creation | Individual identities, rotation, revocation and secret manager. |
| Shared agent user lacks user-level project context | Over-broad access within an entity | Decide delegated identity vs service identity with explicit row scope. |
| Accounting localisation undecided | Incorrect statutory records or tax treatment | Keep source entries as evidence placeholders; approve country localisation before accounting use. |
| Multi-currency policy undecided | Misleading consolidated totals | Block unlike-currency sums; approve FX source and conversion rules. |
| Incomplete backup controls | Data loss or exposed business records | Encrypt, retain offsite, restrict access and test restore. |
| Audit immutability limited to application ORM | Privileged database operator could alter records | Consider external immutable/WORM log export in production. |
| Human roles combined in small teams | SoD conflicts may prevent operations | Approve exception policy with dual control; do not silently weaken checks. |
| Agent proposal becomes stale after source changes | Human decision based on outdated context | Store source identifiers and observed timestamps/version; require revalidation before adoption. |

### 18.2 Open questions requiring owner decision

1. **Delegation of Authority:** What are the actual roles, thresholds, currencies, entity overrides, approval sequences, emergency rules and delegation-on-leave rules?
2. **Multi-currency:** Which currencies are allowed? What FX source, rate date, precision and consolidation policy apply?
3. **Legal entities:** How many entities are in scope? Is there a holding company? Are intercompany transfers or consolidated dashboards required?
4. **Accounting and localisation:** Which jurisdiction and chart of accounts will be used? Does Nexora integrate with an existing accounting system?
5. **Source systems:** Which ERP, bank, spreadsheet or reporting systems provide source facts? Who owns each source and reconciliation rule?
6. **Agent identity:** One shared service identity, one identity per agent, or delegated user context? How is the human sponsor attributed?
7. **Agent token lifecycle:** Which identity provider and secret manager are approved? What are expiry, rotation and revocation requirements?
8. **Stale proposals:** If source data changes after an agent draft is created, must the draft be marked stale, re-run or re-approved?
9. **Hosting:** Cloud, self-hosted or Odoo.sh? Who owns operations, monitoring and patching?
10. **Security and audit:** SSO, MFA, retention period, immutable archive, encryption, incident response and backup location?
11. **Budget and release constraints:** What is the MVP budget and what integrations are funded in the first release?
12. **Sample data:** Should fictional companies/users be seeded only behind an explicit demo flag?
13. **Small-team SoD:** Is there any permitted exception to the rule that an approver cannot record a disbursement? If yes, what dual control and audit evidence are mandatory?
14. **Proposal adoption:** What human roles can adopt or convert a proposal into a real capital request, and what validation must be repeated?
15. **FR-15:** Is a shareholder register or equity lifecycle capability required in a later release? It remains excluded from MVP.

## 19. Traceability to Existing Repository Documentation

This PRD is intended to be the product-level baseline and should remain consistent with the technical documents below.

| Document | Responsibility | PRD relationship |
|---|---|---|
| `README.md` | Runnable MVP, local setup, sample users and top-level exclusions | Keep setup and feature claims consistent with implemented baseline. |
| `docs/architecture.md` | System components, trust boundaries and runtime | Sections 6, 11, 14 and 16. |
| `docs/module-boundaries.md` | Standard Odoo vs Nexora model ownership | Sections 6 and 10. |
| `docs/data-model.md` | Entity relationships, state machine, idempotency and visibility | Sections 10 and 15. |
| `docs/adr/` | Architecture decisions and assumptions | Sections 16 and 18. |
| `docs/threat-model.md` | Assets, actors, controls and residual risk | Section 14. |
| `docs/uat-checklist.md` | Persona-based acceptance and test evidence | Sections 4 and 15. |
| `docs/open-questions.md` | Decisions pending from product owner | Section 18. |
| `docs/backup-restore.md` | Database and filestore recovery | Section 16. |

Any conflict between this PRD and current code must be resolved explicitly: either update implementation and tests to meet the approved requirement, or amend the PRD with a recorded product decision. Do not silently infer an implementation from documentation alone.

## 20. Acceptance and Sign-off

### 20.1 MVP acceptance checklist

- [ ] Entity roles and access rules are approved and tested.
- [ ] Customer, contract, project and budget context works.
- [ ] Capital request lifecycle is implemented and tested.
- [ ] Authority matrix routes approvals correctly.
- [ ] Requester/approver/finance separation of duties is enforced.
- [ ] Disbursement recording and reconciliation are evidence-based.
- [ ] Verified-only dashboard semantics are tested.
- [ ] Agent REST and MCP tools are constrained and tested.
- [ ] AI Agent can create draft proposals but cannot execute financial actions.
- [ ] Audit log is append-only through application workflows.
- [ ] Backup and restore are exercised successfully.
- [ ] UAT is completed by representative personas.
- [ ] Production gaps are accepted or closed before any production use.

### 20.2 Sign-off roles

| Role | Accountability |
|---|---|
| Product Owner | Product scope, priorities, acceptance and open decisions |
| Finance Owner / CFO | DoA, budget controls, source verification and reconciliation policy |
| Executive Sponsor / CEO | Delegation policy, risk acceptance and release authorisation |
| Technical Lead | Architecture, implementation, integrations and technical quality |
| Security / IT Owner | Identity, secrets, network, encryption, backup and monitoring |
| UAT Representatives | Persona workflows and operational usability |

**Approval status:** This document is a proposed product baseline. It is not evidence of approval of real financial authority, production security controls or statutory accounting policy.

---

## Appendix A — Current Local Demo Quick Reference

```bash
docker compose up -d
./scripts/test.sh
./scripts/backup.sh
./scripts/restore.sh backups/nexora-STAMP.dump backups/filestore-STAMP.tar.gz
docker compose down -v
```

- Odoo: `http://localhost:8069`
- Agent REST/MCP: `http://localhost:8080`
- PostgreSQL: internal Compose network only
- Demo users: `nexora-demo` (override before first start)
- Demo administrator: `admin`

## Appendix B — Sample Approval Scenario

The current fictional seed includes a facade package on **Harborlight Retrofit** above the illustrative 50,000 threshold. It requires CFO approval followed by CEO approval. A smaller survey package (`seed-harbor-survey`, `CAP/2026/0002`) is already approved in the sample database for verification purposes.

These records demonstrate workflow behaviour only. They do not establish a real approval limit or financial authority.

# Data model

```mermaid
erDiagram
  RES_COMPANY ||--o{ ORG_UNIT : contains
  RES_COMPANY ||--o{ PROJECT : owns
  RES_PARTNER ||--o{ SALE_ORDER : customer
  RES_PARTNER ||--o{ PROJECT : customer
  SALE_ORDER |o--o| PROJECT : nexora_project
  PROJECT ||--o{ BUDGET : has
  BUDGET ||--o{ BUDGET_LINE : splits
  PROJECT ||--o{ SOURCE_ENTRY : facts
  PROJECT ||--o{ CAPITAL_REQUEST : draws
  BUDGET ||--o{ CAPITAL_REQUEST : envelope
  RES_COMPANY ||--o{ AUTHORITY_RULE : defines
  CAPITAL_REQUEST ||--o{ APPROVAL_STEP : routes
  CAPITAL_REQUEST ||--o| DISBURSEMENT : records
  CAPITAL_REQUEST ||--o{ AUDIT_LOG : history
  RES_COMPANY ||--o| DASHBOARD : snapshot
  RES_USERS ||--o{ AI_PROPOSAL : drafts
```

## Capital request states

`draft` → `submitted` → `approved` → `disbursed` → `reconciled`

`submitted` can go to `rejected` or `cancelled`. `rejected` can return to `draft`. A variance at reconciliation leaves the disbursement in `variance` and the request in `disbursed`.

On submit the addon:

1. Refuses the agent group, a missing project, budget, purpose or positive amount, and an unconfirmed budget.
2. Refuses a second open request with the same entity, project, amount and purpose.
3. Refuses an amount above the remaining capital envelope.
4. Refuses the submit when no authority rule covers the amount.
5. Creates one approval step per matching rule, ordered by sequence.
6. Appends an audit row.

Approve and reject require the current step's role and refuse the requester. A request at or above the sample 50,000 rule waits for the executive role after the approver role. Disbursement requires the finance role, a fully approved request, and a person who is neither the requester nor an approver of that request. Reconciliation requires a source reference and a source amount.

## Idempotency

`UNIQUE(company_id, idempotency_key)` on capital requests and on draft proposals. Empty keys are SQL nulls, so manual drafts do not collide. Reusing a key with a new create raises a user error. The agent service returns the existing proposal when the same key is posted again.

## Visibility

Every Nexora model has a global access rule `company_id in company_ids`. Group permissions grant the operation. The agent group is create+read on proposals and read-only on the operational models. It does not imply the project-manager, approver or finance groups.

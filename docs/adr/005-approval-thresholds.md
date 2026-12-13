# ADR 005 — Illustrative approval thresholds

Status: assumption, needs owner confirmation.

## Context

The owner has not set delegation-of-authority limits.

## Decision

Sample rules, per Lumenforge Holdings:

- Sequence 10, minimum 0, no maximum, role Approver (the sample CFO).
- Sequence 20, minimum 50,000, no maximum, role Executive (the sample CEO).

Bramble and Pike has a single approver rule. Amounts are in the company currency. The sample companies are set to USD when the currency write succeeds. Currency itself is not a product decision.

## Consequences

Any real threshold replaces these rows in Authority matrix. The workflow reads the rules. It does not hard-code 50,000. Separation of duties is separate from the amounts: the requester cannot decide, and an approver of the request cannot record the disbursement.

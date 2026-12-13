# ADR 004 — Contracts on sale.order, facts on source entries

Status: assumption, needs owner confirmation.

## Context

Country and accounting localisation are not confirmed. The proposal says not to replace the accounting system. Community Sales does not have a dedicated contract document, and loading a country chart would pretend that decision had been made.

## Decision

A commercial contract is a `sale.order` with `nexora_is_contract`, dates, a contract value and a link to a project. Revenue and cost figures the dashboard trusts are `nexora.source.entry` rows with `verified` set by finance, each carrying `source_kind` and `source_ref`. Unverified rows stay visible but are excluded from totals.

## Consequences

There is no statutory trial balance in this MVP. When the owner names a country and a source system, source entries can be generated from `account.move` or from an import, and the dashboard query does not have to change. The sample references (`INV-DEMO-1001`, `BILL-DEMO-2001`, `BANK-DEMO-3001`) are fake.

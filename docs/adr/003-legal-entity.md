# ADR 003 — Legal entity is res.company

Status: assumption, needs owner confirmation.

## Context

The number of legal entities is unknown. The product needs entity-scoped access.

## Decision

One `res.company` per legal entity. Record rules use the standard `company_ids` context. Sample data has two entities, Lumenforge Holdings and Bramble and Pike, so isolation can be demonstrated. Organisation structure inside an entity is `nexora.org.unit`, not the HR department model.

## Consequences

Inter-company transactions, consolidation and a holding-company chart are not modelled. A future entity count of one still works: the rules allow a single company. Users are assigned `company_ids` explicitly in the sample seed.

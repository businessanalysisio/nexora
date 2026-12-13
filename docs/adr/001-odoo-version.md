# ADR 001 — Odoo 20 Community, pinned image

Status: assumption, needs owner confirmation.

## Context

The owner has not confirmed Odoo version or edition. The deployment proposal (v1.0, 19/10/2026, draft) says to close version and edition before an implementation plan is confirmed.

## Decision

The demo runs the official image `odoo:20.0-20261203`. That tag is the latest stable Community image published on Docker Hub at the time this repository was created (`20`, `20.0` and `latest` point at the same build). The addon manifest is `20.0.1.0.0` and uses the Odoo 20 access and constraint APIs (`ir.access`, `res.groups.privilege`, `models.Constraint`).

## Consequences

Moving to 18 or 19, or to Enterprise / Odoo.sh, needs a migration pass. The addon depends only on Community modules (`crm`, `sale_management`, `project`, `mail`), so the dependency list itself does not require Enterprise. Edition-only apps (Documents, subscriptions, studio) are not used.

## Alternatives not taken

Odoo 18 or 19 would be a safer long-term pin if the owner's integrator standardises on them. That choice is open.

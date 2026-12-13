# ADR 007 — Sample data is loaded on first install

Status: assumption, needs owner confirmation.

## Context

The demo has to show the journeys without a manual import. The data must be obviously fictional.

## Decision

`post_init_hook` seeds companies, users, partners, CRM, contracts, projects, budgets, source entries, authority rules, capital requests and dashboards when no authority rule exists yet. Names are invented. Passwords come from `NEXORA_DEMO_PASSWORD` and `ODOO_ADMIN_USER_PASSWORD` at first boot. Odoo demo data for CRM, Sales and Projects is disabled (`without_demo = all`) so the database is not filled with Odoo's own fictional companies.

## Consequences

A production install of this addon would also seed once, because the hook does not check an environment flag. Do not install the addon on a database that already holds real companies until that gate exists. Reset the demo with `docker compose down -v`.

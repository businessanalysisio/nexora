# ADR 002 — Docker Compose on a single host

Status: assumption, needs owner confirmation.

## Context

Hosting is not decided: cloud, self-hosted or Odoo.sh are all still open. The MVP has to start with one command.

## Decision

`docker compose up -d` runs Postgres 16, Odoo and the agent service on one machine. Postgres is not published to the host. Odoo is published on 8069 and the agent service on 8080.

## Consequences

This topology is for demonstration and for the automated tests. It is not a production deployment. Odoo.sh or a managed Postgres would replace the compose file without replacing the addon, as long as the addon path and a low-privilege XML-RPC user remain available. Workers are 0 (multithreaded) so a single container can serve the demo. Production sizing is open.

## Why Postgres 16

The Odoo 20 image is tested by Odoo against current Postgres releases. 16 is a conservative pin. The owner can move to the Postgres major their host standardises on.

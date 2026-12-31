# Nexora MVP

Nexora is an enterprise-management MVP: Odoo is the system of record, the `nexora_capital` addon is Capital OS, and a separate service lets an AI agent read permitted data and store draft proposals. The agent cannot approve, pay or disburse.

This repository is a runnable demo with fictional sample data. Version, hosting, country, source systems, entity count and approval limits are **not decided**. Each technical choice is an ADR marked as an assumption.

## One command

```bash
docker compose up -d
```

The first start installs Odoo Community, CRM, Sales, Projects and Capital OS, then loads the sample company. It takes several minutes. Later starts only boot the services.

- Odoo: http://localhost:8069
- Agent REST and MCP: http://localhost:8080

Postgres is not published on the host.

## Sample people

Password for every sample user: `nexora-demo` (override with `NEXORA_DEMO_PASSWORD` before the first start).

| Persona | Login | Legal entity | What they can do |
| --- | --- | --- | --- |
| CEO | gia.lang@lumenforge.example | Lumenforge Holdings | Second approval above the sample threshold, dashboard |
| CFO | marco.est@lumenforge.example | Lumenforge Holdings | First approval. Cannot disburse a request they approved |
| Project manager | priya.dal@lumenforge.example | Lumenforge Holdings | Customers, contracts, projects, budgets, submit requests |
| Finance | nora.kim@lumenforge.example | Lumenforge Holdings | Record a disbursement and reconcile it to a source reference |
| Board | board.reader@lumenforge.example | Lumenforge Holdings | Read only |
| Business analyst | bao.an@lumenforge.example | Lumenforge Holdings | Read only |
| Other-entity PM | ellis.ward@bramblepike.example | Bramble and Pike | Sees only Bramble and Pike |
| AI agent | agent.reader@lumenforge.example | Lumenforge Holdings | Read permitted rows and create draft proposals |
| Administrator | admin | Both sample entities | Authority matrix and configuration. Password `admin` |

The facade package on Harborlight Retrofit is above the sample 50,000 threshold: the CFO approves first, then the CEO. The smaller survey package (`seed-harbor-survey`, CAP/2026/0002) is already approved in this database because the verification screenshots exercised that button. Thresholds are illustrative, not a delegation of authority.

## Agent API

Send `Authorization: Bearer nexora-demo-token`.

```bash
curl -s -H "Authorization: Bearer nexora-demo-token" http://localhost:8080/api/projects
curl -s -H "Authorization: Bearer nexora-demo-token" http://localhost:8080/api/dashboard
curl -s -H "Authorization: Bearer nexora-demo-token" http://localhost:8080/api/tools
curl -s -X POST -H "Authorization: Bearer nexora-demo-token" \
  -H "Content-Type: application/json" \
  -d '{"title":"Hold the facade","body":"A person still has to decide.","idempotency_key":"draft-1"}' \
  http://localhost:8080/api/proposals
```

MCP streamable HTTP is at `http://localhost:8080/mcp` with the same bearer token. The tool list is read methods plus `create_draft_proposal`. There is no approve, pay, disburse or SQL tool.

`/health` and `/ready` are unauthenticated probes and return no business data.

## Tests

```bash
./scripts/test.sh
```

That runs the agent unit tests, the Odoo tests (approval, separation of duties, entity scope, duplicates, audit immutability, agent boundary, verified-only dashboard), then live checks against the running stack.

## Backup

```bash
./scripts/backup.sh
./scripts/restore.sh backups/nexora-STAMP.dump backups/filestore-STAMP.tar.gz
```

See [docs/backup-restore.md](docs/backup-restore.md).

## Reset

```bash
docker compose down -v
docker compose up -d
```

## Documentation

- [Product Requirements Document (PRD)](docs/PRD.md)

- [Architecture](docs/architecture.md)
- [Module boundaries](docs/module-boundaries.md)
- [Data model](docs/data-model.md)
- [ADRs](docs/adr/)
- [Threat model](docs/threat-model.md)
- [UAT checklist](docs/uat-checklist.md)
- [Open questions](docs/open-questions.md)

## What this MVP does not do

Automated bank transfer, AI approval or disbursement, securities or share issuance, replacing the accounting system, portfolio management, IPO features, and the shareholder register (FR-15, Could). The analysis tool is a deterministic variance and risk summary over permitted rows. It is not an LLM call. An external agent uses the tools, then a person decides.

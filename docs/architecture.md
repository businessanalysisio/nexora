# Architecture

Odoo is the system of record. Capital OS is one addon. The agent talks to a separate service, which talks to Odoo as a low-privilege user. Approval, payment and disbursement stay in Odoo, on human roles.

```mermaid
flowchart LR
  people["CEO, CFO, PM, finance, board"]
  agent["AI agent client"]
  odoo["Odoo 20 Community"]
  addon["nexora_capital"]
  mcp["Agent service REST and MCP"]
  pg[("PostgreSQL 16")]

  people --> odoo
  agent -->|"Bearer token"| mcp
  mcp -->|"XML-RPC as agent user"| odoo
  odoo --- addon
  odoo --> pg
```

```mermaid
sequenceDiagram
  participant PM as Project manager
  participant Odoo as Odoo
  participant CFO as Approver
  participant Fin as Finance
  participant Agent as AI agent
  participant MCP as Agent service

  PM->>Odoo: Create customer, contract, project, budget
  PM->>Odoo: Submit capital request
  Odoo->>Odoo: Check envelope, duplicates, authority matrix
  Odoo->>Odoo: Append audit row
  CFO->>Odoo: Approve or reject
  Note over Agent,Odoo: Agent has no approve tool and no ACL to write state
  Fin->>Odoo: Record disbursement after approval
  Fin->>Odoo: Reconcile to a source reference
  Agent->>MCP: Read permitted projects and requests
  MCP->>Odoo: search_read as agent user
  Agent->>MCP: create_draft_proposal
  MCP->>Odoo: create nexora.ai.proposal in draft
```

## Runtime

`docker compose up -d` starts Postgres, Odoo and the agent service. The Odoo entrypoint installs `crm`, `sale_management`, `project` and `nexora_capital` on the first boot and writes a marker into the filestore volume. `list_db` is off and `dbfilter` pins the `nexora` database.

## Trust boundary

The agent service holds the only Odoo credential for the agent user. Callers authenticate to the service with a bearer token. The service drops unknown Odoo methods before XML-RPC. Odoo then applies record rules and the agent group. Both layers have to agree before a draft proposal is stored. Neither layer can move a capital request to approved or create a disbursement for that user.

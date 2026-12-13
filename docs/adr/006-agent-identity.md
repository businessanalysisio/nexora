# ADR 006 — One low-privilege Odoo user for the agent service

Status: assumption, needs owner confirmation.

## Context

The agent must read only what a role and entity allow, and must not approve or disburse. Per-person impersonation was not specified.

## Decision

The MCP/REST process logs into Odoo as `agent.reader@lumenforge.example`, which is only in the AI Agent group and only in Lumenforge Holdings. The service allowlist is `search_read` on a fixed field list, plus `create` on `nexora.ai.proposal`. Callers of the service use a bearer token. Query metadata (tool, company ids, counts, denial) is appended to a log. Bodies are not copied into that log. A process-local rate limit defaults to 30 calls per 60 seconds.

## Consequences

Every agent client shares one Odoo identity. A second entity, a per-user token, or SSO is future work. The Odoo ACLs still apply if the service is bypassed and someone uses the agent password directly against XML-RPC. Both paths are covered by tests.

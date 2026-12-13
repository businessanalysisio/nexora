"""Query log, rate limit and the read/draft operations shared by REST and MCP."""

from __future__ import annotations

import json
import time
from collections import deque
from datetime import datetime, timezone

from nexora_mcp.policy import (
    FIELDS,
    PROPOSAL_INPUTS,
    REQUEST_STATES,
    ROW_LIMIT,
    InvalidProposal,
    PermissionDenied,
    RateLimitExceeded,
    relation_id,
)


class QueryLog:
    def __init__(self, path: str | None = None, max_memory: int = 200):
        self.path = path
        self.entries = deque(maxlen=max_memory)

    def record(self, tool: str, company_ids, *, denied: bool = False, extra=None):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "company_ids": list(company_ids or []),
            "denied": denied,
            "extra": extra or {},
        }
        self.entries.append(entry)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        return entry

    def recent(self):
        return list(self.entries)


class RateLimiter:
    def __init__(self, max_calls: int = 30, window_seconds: int = 60):
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._hits = deque()

    def hit(self):
        now = time.monotonic()
        while self._hits and now - self._hits[0] >= self.window_seconds:
            self._hits.popleft()
        if len(self._hits) >= self.max_calls:
            raise RateLimitExceeded(
                f"Rate limit of {self.max_calls} calls per {self.window_seconds}s reached."
            )
        self._hits.append(now)


class NexoraService:
    def __init__(self, gateway, log: QueryLog, limiter: RateLimiter):
        self.gateway = gateway
        self.log = log
        self.limiter = limiter
        self._companies = None

    def _allowed(self):
        if self._companies is None:
            rows = self.gateway.call(
                "res.company", "search_read", [[]],
                {"fields": FIELDS["res.company"], "limit": ROW_LIMIT},
            )
            self._companies = {row["id"]: row["name"] for row in rows}
        return self._companies

    def _scope(self, tool: str, company_id, extra=None):
        self.limiter.hit()
        allowed = self._allowed()
        if company_id is None:
            used = sorted(allowed)
            domain = [("company_id", "in", used)] if used else [("id", "=", 0)]
        elif company_id not in allowed:
            self.log.record(tool, [company_id], denied=True, extra={"reason": "company"})
            raise PermissionDenied("That legal entity is outside the agent grant.")
        else:
            used = [company_id]
            domain = [("company_id", "=", company_id)]
        if extra:
            domain.extend(extra)
        return domain, used

    def _read(self, tool: str, model: str, company_id, extra=None):
        domain, used = self._scope(tool, company_id, extra)
        rows = self.gateway.call(
            model, "search_read", [domain],
            {"fields": FIELDS[model], "limit": ROW_LIMIT},
        )
        self.log.record(tool, used, extra={"model": model, "count": len(rows)})
        return rows

    def list_legal_entities(self):
        self.limiter.hit()
        rows = [
            {"id": company_id, "name": name}
            for company_id, name in sorted(self._allowed().items())
        ]
        self.log.record("list_legal_entities", [row["id"] for row in rows], extra={"count": len(rows)})
        return rows

    def list_projects(self, company_id=None):
        return self._read("list_projects", "project.project", company_id)

    def list_contracts(self, company_id=None):
        return self._read(
            "list_contracts", "sale.order", company_id,
            extra=[("nexora_is_contract", "=", True)],
        )

    def list_budgets(self, company_id=None, project_id=None):
        extra = [("project_id", "=", project_id)] if project_id else None
        return self._read("list_budgets", "nexora.project.budget", company_id, extra)

    def list_source_entries(self, company_id=None, project_id=None):
        extra = [("project_id", "=", project_id)] if project_id else None
        return self._read("list_source_entries", "nexora.source.entry", company_id, extra)

    def list_capital_requests(self, company_id=None, state=None, project_id=None):
        extra = []
        if state:
            if state not in REQUEST_STATES:
                raise InvalidProposal(f"Unknown capital request state {state!r}.")
            extra.append(("state", "=", state))
        if project_id:
            extra.append(("project_id", "=", project_id))
        return self._read(
            "list_capital_requests", "nexora.capital.request", company_id, extra or None,
        )

    def get_executive_snapshot(self, company_id=None):
        return self._read("get_executive_snapshot", "nexora.executive.dashboard", company_id)

    def analyse_project(self, project_id: int, company_id=None):
        projects = self._read(
            "analyse_project", "project.project", company_id,
            extra=[("id", "=", project_id)],
        )
        if not projects:
            raise PermissionDenied("Project is not visible to the agent user.")
        project = projects[0]
        entity = relation_id(project.get("company_id"))
        budgets = self.list_budgets(company_id=entity, project_id=project_id)
        sources = self.list_source_entries(company_id=entity, project_id=project_id)
        requests = self.list_capital_requests(company_id=entity, project_id=project_id)
        # list_* already wrote query-log rows. The analysis itself does not write.
        return build_analysis(project, budgets, sources, requests)

    def create_draft_proposal(self, payload: dict):
        self.limiter.hit()
        unknown = set(payload) - PROPOSAL_INPUTS
        if unknown:
            raise InvalidProposal(f"Unexpected proposal fields: {', '.join(sorted(unknown))}.")
        title = (payload.get("title") or "").strip()
        body = (payload.get("body") or "").strip()
        if not title or not body:
            raise InvalidProposal("A draft proposal needs a title and a body.")
        company_id = payload.get("company_id")
        if company_id is None:
            allowed = self._allowed()
            if len(allowed) != 1:
                raise InvalidProposal("company_id is required when the agent can see more than one entity.")
            company_id = next(iter(allowed))
        if company_id not in self._allowed():
            self.log.record("create_draft_proposal", [company_id], denied=True)
            raise PermissionDenied("That legal entity is outside the agent grant.")
        key = payload.get("idempotency_key") or False
        if key:
            existing = self.gateway.call(
                "nexora.ai.proposal", "search_read",
                [[("idempotency_key", "=", key), ("company_id", "=", company_id)]],
                {"fields": FIELDS["nexora.ai.proposal"], "limit": 1},
            )
            if existing:
                self.log.record(
                    "create_draft_proposal", [company_id],
                    extra={"created": False, "idempotency_key": key},
                )
                return {"created": False, "proposal": existing[0]}
        odoo_payload = {
            "name": title,
            "question": payload.get("question") or False,
            "body": body,
            "company_id": company_id,
            "project_id": payload.get("project_id") or False,
            "capital_request_id": payload.get("capital_request_id") or False,
            "idempotency_key": key,
            "evidence_note": payload.get("evidence_note") or False,
        }
        created = self.gateway.call("nexora.ai.proposal", "create", [odoo_payload])
        proposal_id = created[0] if isinstance(created, list) else created
        self.log.record(
            "create_draft_proposal", [company_id],
            extra={"created": True, "proposal_id": proposal_id, "body_chars": len(body)},
        )
        return {"created": True, "id": proposal_id, "state": "draft"}


def build_analysis(project, budgets, sources, requests):
    verified = [row for row in sources if row.get("verified")]
    unverified = [row for row in sources if not row.get("verified")]
    revenue = sum(row.get("amount") or 0 for row in verified if row.get("entry_type") == "revenue")
    cost = sum(row.get("amount") or 0 for row in verified if row.get("entry_type") == "cost")
    confirmed = [row for row in budgets if row.get("state") == "confirmed"]
    envelope = sum(row.get("capital_limit") or 0 for row in confirmed)
    open_requests = [row for row in requests if row.get("state") in ("draft", "submitted", "approved")]
    committed = sum(
        row.get("amount") or 0
        for row in requests
        if row.get("state") in ("submitted", "approved", "disbursed", "reconciled")
    )
    risks = []
    if not sources:
        risks.append({
            "code": "missing_sources",
            "message": "No source entries are linked to this project.",
        })
    if unverified:
        risks.append({
            "code": "unverified_sources",
            "message": f"{len(unverified)} source entries are not verified and are excluded from the totals.",
        })
    if not confirmed:
        risks.append({
            "code": "missing_budget",
            "message": "There is no confirmed project budget.",
        })
    elif committed > envelope:
        risks.append({
            "code": "over_envelope",
            "message": f"Committed capital {committed:.2f} exceeds the envelope {envelope:.2f}.",
        })
    waiting = [row for row in requests if row.get("state") == "submitted"]
    if waiting:
        risks.append({
            "code": "awaiting_decision",
            "message": f"{len(waiting)} capital request(s) are waiting for a person to decide.",
        })
    evidence = [
        {"model": "nexora.source.entry", "id": row["id"], "source_ref": row.get("source_ref"), "verified": row.get("verified")}
        for row in sources
    ]
    recommendation = (
        "Draft for a person to review. "
        f"Verified revenue {revenue:.2f}, verified cost {cost:.2f}, "
        f"capital envelope {envelope:.2f}, committed {committed:.2f}. "
        "This draft does not approve, pay or disburse."
    )
    if risks:
        recommendation += " Risks: " + "; ".join(item["message"] for item in risks)
    return {
        "project": {"id": project.get("id"), "name": project.get("name")},
        "verified_revenue": revenue,
        "verified_cost": cost,
        "capital_envelope": envelope,
        "committed_capital": committed,
        "open_request_count": len(open_requests),
        "risks": risks,
        "evidence": evidence,
        "draft_recommendation": recommendation,
    }

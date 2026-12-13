"""Hard boundaries for the Nexora agent surface."""

from __future__ import annotations

ALLOWED_CALLS = frozenset({
    ("res.company", "search_read"),
    ("project.project", "search_read"),
    ("sale.order", "search_read"),
    ("nexora.project.budget", "search_read"),
    ("nexora.source.entry", "search_read"),
    ("nexora.capital.request", "search_read"),
    ("nexora.executive.dashboard", "search_read"),
    ("nexora.ai.proposal", "search_read"),
    ("nexora.ai.proposal", "create"),
})

READ_TOOLS = frozenset({
    "list_legal_entities",
    "list_projects",
    "list_contracts",
    "list_budgets",
    "list_source_entries",
    "list_capital_requests",
    "get_executive_snapshot",
    "analyse_project",
})

WRITE_TOOLS = frozenset({"create_draft_proposal"})

ALLOWED_TOOLS = READ_TOOLS | WRITE_TOOLS

FORBIDDEN_NAME_PARTS = (
    "approve",
    "reject",
    "disburse",
    "disbursement",
    "payment",
    "pay",
    "sql",
    "unlink",
    "delete",
    "write",
    "execute",
    "transfer",
)

FIELDS = {
    "res.company": ["id", "name"],
    "project.project": ["id", "name", "partner_id", "company_id", "user_id"],
    "sale.order": [
        "id", "name", "partner_id", "company_id", "state",
        "nexora_is_contract", "nexora_contract_value", "nexora_project_id",
        "nexora_contract_start", "nexora_contract_end",
    ],
    "nexora.project.budget": [
        "id", "name", "project_id", "company_id", "state",
        "planned_total", "capital_limit",
    ],
    "nexora.source.entry": [
        "id", "name", "project_id", "company_id", "entry_type", "amount",
        "date", "source_kind", "source_ref", "verified",
    ],
    "nexora.capital.request": [
        "id", "name", "project_id", "budget_id", "company_id", "requester_id",
        "amount", "purpose", "state", "budget_remaining",
    ],
    "nexora.executive.dashboard": [
        "id", "name", "company_id", "verified_revenue", "verified_cost",
        "verified_margin", "budget_total", "capital_limit",
        "pending_request_amount", "approved_request_amount", "disbursed_amount",
        "open_request_count", "unverified_entry_count", "projects_missing_sources",
        "variance_count", "project_count", "data_as_of", "source_note",
    ],
    "nexora.ai.proposal": [
        "id", "name", "company_id", "state", "project_id",
        "capital_request_id", "question", "body",
    ],
}

PROPOSAL_INPUTS = frozenset({
    "title", "question", "body", "project_id", "capital_request_id",
    "idempotency_key", "company_id", "evidence_note",
})

REQUEST_STATES = frozenset({
    "draft", "submitted", "approved", "rejected",
    "disbursed", "reconciled", "cancelled",
})

ROW_LIMIT = 50


class PolicyError(Exception):
    """Base class for refusals the agent must see as a denial, not a retry hint."""


class ForbiddenOperation(PolicyError):
    def __init__(self, model: str, method: str):
        self.model = model
        self.method = method
        super().__init__(
            f"Refused {model}.{method}. The agent cannot approve, pay, disburse, delete or run arbitrary calls."
        )


class PermissionDenied(PolicyError):
    pass


class RateLimitExceeded(PolicyError):
    pass


class InvalidProposal(PolicyError):
    pass


def assert_registry_safe(tool_names: set[str] | frozenset[str]) -> None:
    names = set(tool_names)
    if names != set(ALLOWED_TOOLS):
        raise AssertionError(f"Tool registry {sorted(names)} != {sorted(ALLOWED_TOOLS)}")
    for name in names:
        lowered = name.lower()
        for part in FORBIDDEN_NAME_PARTS:
            if part in lowered:
                raise AssertionError(f"Tool {name} contains forbidden word {part}")
    methods = {method for _, method in ALLOWED_CALLS}
    if not methods <= {"search_read", "create"}:
        raise AssertionError(f"Unexpected Odoo methods: {methods}")
    writers = {model for model, method in ALLOWED_CALLS if method == "create"}
    if writers != {"nexora.ai.proposal"}:
        raise AssertionError(f"Unexpected write models: {writers}")
    for model, fields in FIELDS.items():
        for field in fields:
            if field.lower() in {"password", "vat", "email", "phone", "bank_account"}:
                raise AssertionError(f"{model}.{field} is more data than the agent needs")


def relation_id(value):
    if isinstance(value, (list, tuple)):
        return value[0] if value else None
    return value or None

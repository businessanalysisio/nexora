import json

from nexora_mcp.gateway import OdooGateway
from nexora_mcp.policy import PermissionDenied, RateLimitExceeded
from nexora_mcp.server import build_app, build_server
from nexora_mcp.service import NexoraService, QueryLog, RateLimiter


class FakeRpc:
    def __init__(self):
        self.calls = []
        self.proposals = []

    def execute_kw(self, model, method, args, kwargs):
        self.calls.append((model, method, args, kwargs))
        if model == "res.company":
            return [{"id": 1, "name": "Lumenforge Holdings"}]
        if model == "project.project":
            return [{
                "id": 5, "name": "Harborlight Retrofit",
                "partner_id": [3, "Copperline Studio"],
                "company_id": [1, "Lumenforge Holdings"],
                "user_id": [7, "Priya Dal"],
            }]
        if model == "nexora.project.budget":
            return [{
                "id": 2, "name": "Harborlight budget", "project_id": [5, "Harborlight Retrofit"],
                "company_id": [1, "Lumenforge Holdings"], "state": "confirmed",
                "planned_total": 250000, "capital_limit": 120000,
            }]
        if model == "nexora.source.entry":
            return [
                {
                    "id": 1, "name": "Invoice", "project_id": [5, "Harborlight Retrofit"],
                    "company_id": [1, "Lumenforge Holdings"], "entry_type": "revenue",
                    "amount": 60000, "date": "2026-09-30", "source_kind": "invoice",
                    "source_ref": "INV-DEMO-1001", "verified": True,
                },
                {
                    "id": 2, "name": "Note", "project_id": [5, "Harborlight Retrofit"],
                    "company_id": [1, "Lumenforge Holdings"], "entry_type": "cost",
                    "amount": 5000, "date": "2026-11-30", "source_kind": "manual",
                    "source_ref": "NOTE-DEMO-1", "verified": False,
                },
            ]
        if model == "nexora.capital.request":
            return [{
                "id": 9, "name": "CAP/2026/0002", "project_id": [5, "Harborlight Retrofit"],
                "budget_id": [2, "Harborlight budget"], "company_id": [1, "Lumenforge Holdings"],
                "requester_id": [7, "Priya Dal"], "amount": 25000, "purpose": "Survey",
                "state": "submitted", "budget_remaining": 85000,
            }]
        if model == "nexora.executive.dashboard":
            return [{
                "id": 1, "name": "Lumenforge dashboard", "company_id": [1, "Lumenforge Holdings"],
                "verified_revenue": 60000, "verified_cost": 22000, "verified_margin": 38000,
                "budget_total": 250000, "capital_limit": 120000,
                "pending_request_amount": 105000, "approved_request_amount": 0,
                "disbursed_amount": 10000, "open_request_count": 3,
                "unverified_entry_count": 1, "projects_missing_sources": 1,
                "variance_count": 0, "project_count": 2,
                "data_as_of": "2026-12-13 00:00:00",
                "source_note": "Verified rows only.",
            }]
        if model == "nexora.ai.proposal" and method == "search_read":
            key = None
            for term in args[0]:
                if term[0] == "idempotency_key":
                    key = term[2]
            return [row for row in self.proposals if row.get("idempotency_key") == key]
        if model == "nexora.ai.proposal" and method == "create":
            payload = args[0]
            assert "state" not in payload
            row = {"id": 50 + len(self.proposals), **payload, "state": "draft"}
            self.proposals.append(row)
            return row["id"]
        if model == "sale.order":
            return []
        raise AssertionError((model, method, args, kwargs))


def _service(max_calls=30):
    rpc = FakeRpc()
    service = NexoraService(OdooGateway(rpc), QueryLog(), RateLimiter(max_calls=max_calls, window_seconds=60))
    return service, rpc


def test_company_outside_grant_is_denied_and_logged():
    service, rpc = _service()
    try:
        service.list_projects(company_id=99)
    except PermissionDenied:
        pass
    else:
        raise AssertionError("foreign company was allowed")
    assert rpc.calls[0][0] == "res.company"
    assert all(call[0] != "project.project" for call in rpc.calls)
    assert service.log.recent()[-1]["denied"] is True


def test_analysis_ignores_unverified_amounts_and_does_not_write():
    service, rpc = _service()
    report = service.analyse_project(5)
    assert report["verified_revenue"] == 60000
    assert report["verified_cost"] == 0
    assert any(risk["code"] == "unverified_sources" for risk in report["risks"])
    assert "does not approve" in report["draft_recommendation"]
    assert all(call[1] == "search_read" for call in rpc.calls)


def test_draft_proposal_is_create_only_and_idempotent():
    service, rpc = _service()
    first = service.create_draft_proposal({
        "title": "Hold the facade",
        "body": "A person still has to decide.",
        "idempotency_key": "draft-1",
        "project_id": 5,
    })
    assert first["created"] is True
    assert first["state"] == "draft"
    create_calls = [call for call in rpc.calls if call[1] == "create"]
    assert len(create_calls) == 1
    assert create_calls[0][0] == "nexora.ai.proposal"
    assert "state" not in create_calls[0][2][0]
    second = service.create_draft_proposal({
        "title": "Hold the facade",
        "body": "A person still has to decide.",
        "idempotency_key": "draft-1",
    })
    assert second["created"] is False
    assert len([call for call in rpc.calls if call[1] == "create"]) == 1


def test_proposal_rejects_workflow_fields():
    service, _rpc = _service()
    try:
        service.create_draft_proposal({
            "title": "Nope",
            "body": "Nope",
            "state": "approved",
        })
    except Exception as exc:
        assert "state" in str(exc).lower() or "unexpected" in str(exc).lower()
    else:
        raise AssertionError("state was accepted")


def test_rate_limit():
    service, _rpc = _service(max_calls=2)
    service.list_legal_entities()
    service.list_legal_entities()
    try:
        service.list_legal_entities()
    except RateLimitExceeded:
        return
    raise AssertionError("rate limit did not trip")


def test_registered_tools_match_policy():
    service, _rpc = _service()
    server = build_server(service)
    names = {tool.name for tool in server._tool_manager.list_tools()}
    from nexora_mcp.policy import ALLOWED_TOOLS
    assert names == set(ALLOWED_TOOLS)


def test_http_auth_and_routes():
    from starlette.testclient import TestClient

    service, rpc = _service()
    app = build_app(service, "test-token")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/projects").status_code == 401
        denied = client.post(
            "/api/proposals",
            headers={"Authorization": "Bearer wrong"},
            json={"title": "x", "body": "y"},
        )
        assert denied.status_code == 401
        ok = client.get("/api/projects", headers={"Authorization": "Bearer test-token"})
        assert ok.status_code == 200
        assert ok.json()[0]["name"] == "Harborlight Retrofit"
        tools = client.get("/api/tools", headers={"Authorization": "Bearer test-token"})
        body = tools.json()["tools"]
        assert "create_draft_proposal" in body
        assert not any("approve" in name or "disburse" in name or "pay" in name for name in body)
        created = client.post(
            "/api/proposals",
            headers={"Authorization": "Bearer test-token"},
            json={"title": "Review Harborlight", "body": "Draft only.", "idempotency_key": "http-1"},
        )
        assert created.status_code == 201
        assert created.json()["state"] == "draft"
        blocked = client.post(
            "/api/proposals",
            headers={"Authorization": "Bearer test-token"},
            json={"title": "x", "body": "y", "action_approve": True},
        )
        assert blocked.status_code == 400
    assert all(call[1] != "action_approve" for call in rpc.calls)
    assert json.dumps(rpc.calls)

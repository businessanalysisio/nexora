"""Live checks against a running Nexora stack. Skipped unless NEXORA_LIVE=1."""

import os
import xmlrpc.client

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("NEXORA_LIVE") != "1", reason="set NEXORA_LIVE=1")


def _xmlrpc():
    url = os.environ.get("ODOO_URL", "http://odoo:8069").rstrip("/")
    db = os.environ.get("ODOO_DB", "nexora")
    user = os.environ.get("ODOO_USER", "agent.reader@lumenforge.example")
    password = os.environ.get("ODOO_PASSWORD", "nexora-demo")
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, user, password, {})
    assert uid, "agent user could not authenticate"
    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    return db, uid, password, models


def test_agent_user_cannot_approve_or_disburse_in_odoo():
    db, uid, password, models = _xmlrpc()
    ids = models.execute_kw(
        db, uid, password, "nexora.capital.request", "search",
        [[["state", "=", "submitted"]]], {"limit": 1},
    )
    assert ids, "expected a submitted sample request"
    with pytest.raises(xmlrpc.client.Fault):
        models.execute_kw(db, uid, password, "nexora.capital.request", "action_approve", [ids])
    with pytest.raises(xmlrpc.client.Fault):
        models.execute_kw(
            db, uid, password, "nexora.capital.request", "write",
            [ids, {"state": "approved"}],
        )
    with pytest.raises(xmlrpc.client.Fault):
        models.execute_kw(
            db, uid, password, "nexora.disbursement", "create",
            [{"request_id": ids[0], "amount": 1}],
        )
    projects = models.execute_kw(
        db, uid, password, "project.project", "search_read",
        [[]], {"fields": ["name"], "limit": 20},
    )
    names = {row["name"] for row in projects}
    assert "Harborlight Retrofit" in names
    assert "Pike Market Hall" not in names


def test_rest_draft_and_auth():
    import httpx

    base = os.environ.get("NEXORA_API_URL", "http://mcp:8080").rstrip("/")
    token = os.environ.get("NEXORA_MCP_TOKEN", "nexora-demo-token")
    health = httpx.get(f"{base}/health", timeout=30)
    assert health.status_code == 200
    denied = httpx.get(f"{base}/api/projects", timeout=30)
    assert denied.status_code == 401
    headers = {"Authorization": f"Bearer {token}"}
    projects = httpx.get(f"{base}/api/projects", headers=headers, timeout=30)
    assert projects.status_code == 200
    assert any(row["name"] == "Harborlight Retrofit" for row in projects.json())
    tools = httpx.get(f"{base}/api/tools", headers=headers, timeout=30).json()["tools"]
    blob = " ".join(tools)
    for banned in ("approve", "disburse", "payment", "unlink", "sql"):
        assert banned not in blob
    created = httpx.post(
        f"{base}/api/proposals",
        headers=headers,
        timeout=30,
        json={
            "title": "Live draft",
            "body": "Read-only recommendation for a person.",
            "idempotency_key": "live-draft-1",
            "evidence_note": "Harborlight verified sources",
        },
    )
    assert created.status_code == 201
    assert created.json()["state"] == "draft"
    again = httpx.post(
        f"{base}/api/proposals",
        headers=headers,
        timeout=30,
        json={
            "title": "Live draft",
            "body": "Read-only recommendation for a person.",
            "idempotency_key": "live-draft-1",
        },
    )
    assert again.status_code == 201
    assert again.json()["created"] is False

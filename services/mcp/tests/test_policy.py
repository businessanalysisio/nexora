from nexora_mcp.policy import (
    ALLOWED_CALLS,
    ALLOWED_TOOLS,
    ForbiddenOperation,
    assert_registry_safe,
)
from nexora_mcp.gateway import OdooGateway


class Boom(Exception):
    pass


class FakeRpc:
    def __init__(self):
        self.calls = []

    def execute_kw(self, model, method, args, kwargs):
        self.calls.append((model, method, args, kwargs))
        raise Boom("transport should not run")


def test_allowlist_shape():
    assert_registry_safe(set(ALLOWED_TOOLS))
    assert {method for _, method in ALLOWED_CALLS} <= {"search_read", "create"}
    assert {model for model, method in ALLOWED_CALLS if method == "create"} == {"nexora.ai.proposal"}


def test_gateway_blocks_workflow_sql_and_context():
    rpc = FakeRpc()
    gateway = OdooGateway(rpc)
    for method in (
        "action_approve",
        "action_reject",
        "action_record_disbursement",
        "action_reconcile",
        "write",
        "unlink",
    ):
        try:
            gateway.call("nexora.capital.request", method, [[1]])
        except ForbiddenOperation:
            pass
        else:
            raise AssertionError(method)
    try:
        gateway.call("nexora.capital.request", "search_read", [[]], {"context": {"sudo": True}})
    except ForbiddenOperation:
        pass
    else:
        raise AssertionError("context was accepted")
    try:
        gateway.call("nexora.ai.proposal", "create", [{"name": "x", "state": "approved"}])
    except ForbiddenOperation:
        pass
    else:
        raise AssertionError("state was accepted")
    assert rpc.calls == []


def test_registry_rejects_a_payment_tool():
    try:
        assert_registry_safe(set(ALLOWED_TOOLS) | {"record_payment"})
    except AssertionError:
        return
    raise AssertionError("payment tool was accepted")

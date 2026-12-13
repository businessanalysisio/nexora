"""XML-RPC gateway that refuses anything outside the allowlist."""

from __future__ import annotations

import xmlrpc.client

from nexora_mcp.policy import ALLOWED_CALLS, FIELDS, ForbiddenOperation


class XmlRpcOdoo:
    def __init__(self, url: str, db: str, user: str, password: str):
        self.url = url.rstrip("/")
        self.db = db
        self.user = user
        self.password = password
        self.uid = None
        self._models = None

    def connect(self) -> int:
        common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(self.db, self.user, self.password, {})
        if not uid:
            raise ConnectionError("Odoo rejected the Nexora agent user.")
        self.uid = uid
        self._models = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object", allow_none=True)
        return uid

    def execute_kw(self, model: str, method: str, args, kwargs):
        if self.uid is None or self._models is None:
            self.connect()
        return self._models.execute_kw(
            self.db, self.uid, self.password, model, method, args, kwargs or {},
        )


class OdooGateway:
    """The only object allowed to call Odoo.

    ``call`` checks the model and method before the transport runs. Context
    from callers is dropped so a tool cannot smuggle ``sudo`` or a raw query.
    """

    _SAFE_KWARGS = frozenset({"fields", "limit", "offset", "order"})

    def __init__(self, rpc):
        self.rpc = rpc

    def call(self, model: str, method: str, args=None, kwargs=None):
        if (model, method) not in ALLOWED_CALLS:
            raise ForbiddenOperation(model, method)
        safe_kwargs = {}
        for key, value in (kwargs or {}).items():
            if key not in self._SAFE_KWARGS:
                raise ForbiddenOperation(model, method)
            safe_kwargs[key] = value
        if method == "search_read":
            allowed_fields = FIELDS.get(model, [])
            requested = safe_kwargs.get("fields")
            if requested is None:
                safe_kwargs["fields"] = list(allowed_fields)
            else:
                unknown = [field for field in requested if field not in allowed_fields]
                if unknown:
                    raise ForbiddenOperation(model, method)
            limit = int(safe_kwargs.get("limit") or 50)
            safe_kwargs["limit"] = min(limit, 50)
        if method == "create" and model == "nexora.ai.proposal":
            payload = dict(args[0] if args else {})
            if "state" in payload:
                raise ForbiddenOperation(model, method)
            args = [payload]
        return self.rpc.execute_kw(model, method, list(args or []), safe_kwargs)

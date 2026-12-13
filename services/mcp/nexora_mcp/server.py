"""MCP and REST front for the Nexora agent. No approve, pay or disburse tool exists."""

from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer
from starlette.responses import JSONResponse

from nexora_mcp.policy import (
    ALLOWED_TOOLS,
    InvalidProposal,
    PermissionDenied,
    PolicyError,
    RateLimitExceeded,
    assert_registry_safe,
)


INSTRUCTIONS = (
    "You are a read-only analyst for Nexora Capital OS. "
    "You may read projects, contracts, budgets, source entries, capital requests "
    "and the executive snapshot for legal entities granted to this agent user, "
    "and you may create a draft proposal for a person to review. "
    "You cannot approve, reject, pay, disburse, delete, change a workflow state, "
    "or run a query outside these tools. If a tool is not listed, you cannot do it."
)


def build_server(service) -> MCPServer:
    server = MCPServer(
        name="nexora-capital-os",
        instructions=INSTRUCTIONS,
    )

    def dump(payload):
        return json.dumps(payload, default=str)

    @server.tool(structured_output=False)
    def list_legal_entities() -> str:
        """List legal entities the agent user is allowed to see."""
        return dump(service.list_legal_entities())

    @server.tool(structured_output=False)
    def list_projects(company_id: int | None = None) -> str:
        """List projects in the granted legal entities. Read only."""
        return dump(service.list_projects(company_id))

    @server.tool(structured_output=False)
    def list_contracts(company_id: int | None = None) -> str:
        """List Nexora commercial contracts (sales orders flagged as contracts). Read only."""
        return dump(service.list_contracts(company_id))

    @server.tool(structured_output=False)
    def list_budgets(company_id: int | None = None, project_id: int | None = None) -> str:
        """List project budgets. Read only."""
        return dump(service.list_budgets(company_id, project_id))

    @server.tool(structured_output=False)
    def list_source_entries(company_id: int | None = None, project_id: int | None = None) -> str:
        """List financial source entries, including whether each one is verified. Read only."""
        return dump(service.list_source_entries(company_id, project_id))

    @server.tool(structured_output=False)
    def list_capital_requests(
        company_id: int | None = None,
        state: str | None = None,
        project_id: int | None = None,
    ) -> str:
        """List capital requests and their status. Read only. Does not decide them."""
        return dump(service.list_capital_requests(company_id, state, project_id))

    @server.tool(structured_output=False)
    def get_executive_snapshot(company_id: int | None = None) -> str:
        """Read the executive dashboard. Totals include verified source entries only."""
        return dump(service.get_executive_snapshot(company_id))

    @server.tool(structured_output=False)
    def analyse_project(project_id: int, company_id: int | None = None) -> str:
        """Compare a project with its budget and verified sources and list risks. Does not write."""
        return dump(service.analyse_project(project_id, company_id))

    @server.tool(structured_output=False)
    def create_draft_proposal(
        title: str,
        body: str,
        question: str | None = None,
        project_id: int | None = None,
        capital_request_id: int | None = None,
        company_id: int | None = None,
        idempotency_key: str | None = None,
        evidence_note: str | None = None,
    ) -> str:
        """Store a draft recommendation for a person to review. Cannot approve or disburse."""
        return dump(service.create_draft_proposal({
            "title": title,
            "body": body,
            "question": question,
            "project_id": project_id,
            "capital_request_id": capital_request_id,
            "company_id": company_id,
            "idempotency_key": idempotency_key,
            "evidence_note": evidence_note,
        }))

    def _error(exc: Exception):
        if isinstance(exc, InvalidProposal):
            status = 400
        elif isinstance(exc, RateLimitExceeded):
            status = 429
        elif isinstance(exc, PolicyError):
            status = 403
        else:
            status = 400
        return JSONResponse({"error": str(exc)}, status_code=status)

    @server.custom_route("/health", methods=["GET"])
    async def health(_request):
        return JSONResponse({"status": "ok"})

    @server.custom_route("/ready", methods=["GET"])
    async def ready(_request):
        try:
            entities = service.list_legal_entities()
        except Exception as exc:  # connection failures stay on this probe
            return JSONResponse({"status": "not_ready", "error": str(exc)}, status_code=503)
        return JSONResponse({"status": "ready", "entities": len(entities)})

    @server.custom_route("/api/tools", methods=["GET"])
    async def api_tools(_request):
        names = sorted(tool.name for tool in server._tool_manager.list_tools())
        assert_registry_safe(set(names))
        return JSONResponse({"tools": names})

    @server.custom_route("/api/projects", methods=["GET"])
    async def api_projects(request):
        try:
            return JSONResponse(service.list_projects(_company(request)))
        except PolicyError as exc:
            return _error(exc)

    @server.custom_route("/api/contracts", methods=["GET"])
    async def api_contracts(request):
        try:
            return JSONResponse(service.list_contracts(_company(request)))
        except PolicyError as exc:
            return _error(exc)

    @server.custom_route("/api/capital-requests", methods=["GET"])
    async def api_requests(request):
        try:
            return JSONResponse(service.list_capital_requests(
                _company(request),
                request.query_params.get("state"),
                _optional_int(request, "project_id"),
            ))
        except PolicyError as exc:
            return _error(exc)

    @server.custom_route("/api/dashboard", methods=["GET"])
    async def api_dashboard(request):
        try:
            return JSONResponse(service.get_executive_snapshot(_company(request)))
        except PolicyError as exc:
            return _error(exc)

    @server.custom_route("/api/projects/{project_id}/analysis", methods=["GET"])
    async def api_analysis(request):
        try:
            project_id = int(request.path_params["project_id"])
            return JSONResponse(service.analyse_project(project_id, _company(request)))
        except PolicyError as exc:
            return _error(exc)
        except ValueError:
            return JSONResponse({"error": "project_id must be an integer"}, status_code=400)

    @server.custom_route("/api/proposals", methods=["POST"])
    async def api_proposals(request):
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse({"error": "Expected a JSON body."}, status_code=400)
        if not isinstance(payload, dict):
            return JSONResponse({"error": "Expected a JSON object."}, status_code=400)
        try:
            return JSONResponse(service.create_draft_proposal(payload), status_code=201)
        except (PolicyError, InvalidProposal) as exc:
            return _error(exc)

    @server.custom_route("/api/query-log", methods=["GET"])
    async def api_query_log(_request):
        return JSONResponse(service.log.recent())

    names = {tool.name for tool in server._tool_manager.list_tools()}
    assert_registry_safe(names)
    if names != ALLOWED_TOOLS:
        raise RuntimeError("MCP tool registry drifted from the policy allowlist.")
    return server


def _company(request):
    raw = request.query_params.get("company_id")
    if raw in (None, ""):
        return None
    return int(raw)


def _optional_int(request, key):
    raw = request.query_params.get(key)
    if raw in (None, ""):
        return None
    return int(raw)


class BearerAuth:
    """Require a bearer token on every route except the public probes."""

    PUBLIC = {"/health", "/ready"}

    def __init__(self, app, token: str):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or scope.get("path") in self.PUBLIC:
            await self.app(scope, receive, send)
            return
        headers = {key.decode().lower(): value.decode() for key, value in scope.get("headers", [])}
        if headers.get("authorization") != f"Bearer {self.token}":
            response = JSONResponse({"error": "unauthorized"}, status_code=401)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


def build_app(service, token: str):
    server = build_server(service)
    starlette_app = server.streamable_http_app(
        host="0.0.0.0",
        stateless_http=True,
        json_response=True,
        streamable_http_path="/mcp",
    )
    return BearerAuth(starlette_app, token)

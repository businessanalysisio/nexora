"""Process entrypoint."""

from __future__ import annotations

import os

import uvicorn

from nexora_mcp.gateway import OdooGateway, XmlRpcOdoo
from nexora_mcp.server import build_app
from nexora_mcp.service import NexoraService, QueryLog, RateLimiter


def build_from_env():
    rpc = XmlRpcOdoo(
        url=os.environ.get("ODOO_URL", "http://odoo:8069"),
        db=os.environ.get("ODOO_DB", "nexora"),
        user=os.environ.get("ODOO_USER", "agent.reader@lumenforge.example"),
        password=os.environ.get("ODOO_PASSWORD", "nexora-demo"),
    )
    service = NexoraService(
        gateway=OdooGateway(rpc),
        log=QueryLog(path=os.environ.get("NEXORA_QUERY_LOG") or None),
        limiter=RateLimiter(
            max_calls=int(os.environ.get("NEXORA_RATE_LIMIT", "30")),
            window_seconds=int(os.environ.get("NEXORA_RATE_WINDOW", "60")),
        ),
    )
    token = os.environ.get("NEXORA_MCP_TOKEN", "nexora-demo-token")
    return build_app(service, token)


def main():
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(build_from_env(), host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()

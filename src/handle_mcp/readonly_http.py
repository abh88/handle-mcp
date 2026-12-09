"""Authenticated loopback-only HTTP harness for the read-only MCP server."""

import os
import re
from hmac import compare_digest

from starlette.datastructures import Headers
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

HOST = "127.0.0.1"
PORT = 8765
TOKEN_ENV = "HANDLE_READONLY_HTTP_TOKEN"


class TokenGate:
    """Reject unauthenticated requests before they reach the MCP application."""

    def __init__(self, app: ASGIApp, token: str):
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
            raise ValueError(f"Set {TOKEN_ENV} to a randomly generated URL-safe token.")
        self.app = app
        self.expected = b"Bearer " + token.encode("ascii")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http":
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
            return
        values = [value for key, value in scope["headers"] if key.lower() == b"authorization"]
        if len(values) != 1 or not compare_digest(values[0], self.expected):
            response = Response("Unauthorized", 401, headers={"WWW-Authenticate": "Bearer"})
            await response(scope, receive, send)
            return
        headers = Headers(scope=scope)
        if headers.get("host") != f"{HOST}:{PORT}" or headers.get("origin") is not None:
            await Response("Forbidden", 403)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def build_http_app(token: str) -> ASGIApp:
    """Build the private test harness; never publish this as a public service."""
    from mcp.server.transport_security import TransportSecuritySettings

    from handle_mcp.readonly import build_server

    app = build_server().streamable_http_app(
        stateless_http=True,
        json_response=True,
        max_request_body_size=65536,
        transport_security=TransportSecuritySettings(
            allowed_hosts=[f"{HOST}:{PORT}"],
            allowed_origins=[],
        ),
    )
    return TokenGate(app, token)


def main() -> None:
    import uvicorn

    from handle_mcp.cli import configure_logging

    configure_logging()
    uvicorn.run(
        build_http_app(os.environ.get(TOKEN_ENV, "")),
        host=HOST,
        port=PORT,
        proxy_headers=False,
        access_log=False,
        ws="none",
        limit_concurrency=8,
    )


if __name__ == "__main__":
    main()

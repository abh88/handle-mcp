"""Validate the real MCP HTTP transport with fake stores and no live logins."""

import json

from starlette.testclient import TestClient

from handle_mcp.readonly import READ_TOOLS
from handle_mcp.readonly_http import HOST, PORT, build_http_app

TOKEN = "b" * 43


def test_http_protocol_only_exposes_read_tools():
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-03-26",
    }
    with TestClient(
        build_http_app(TOKEN), base_url=f"http://{HOST}:{PORT}"
    ) as client:

        def rpc(method, params, request_id):
            response = client.post(
                "/mcp",
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "method": method,
                    "params": params,
                    "id": request_id,
                },
            )
            assert response.status_code == 200, response.text
            return response.json()

        initialized = rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
            1,
        )
        assert "result" in initialized
        ready = client.post(
            "/mcp",
            headers=headers,
            json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        )
        assert ready.status_code in (200, 202, 204)
        tools = rpc("tools/list", {}, 2)["result"]["tools"]
        assert {tool["name"] for tool in tools} == set(READ_TOOLS)
        result = rpc(
            "tools/call",
            {"name": "search_products", "arguments": {"query": "mælk", "stores": ["fake"]}},
            3,
        )["result"]
        assert not result.get("isError", False)
        text = "".join(part["text"] for part in result["content"] if part["type"] == "text")
        assert json.loads(text)["fake"][0]["price"] == "12.95"
        denied = rpc("tools/call", {"name": "get_cart", "arguments": {}}, 4)
        assert "error" in denied or denied.get("result", {}).get("isError") is True
        unauthenticated = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "method": "tools/list", "id": 5},
        )
        assert unauthenticated.status_code == 401

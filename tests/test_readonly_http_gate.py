"""Exercise the local gate without a retailer account or the MCP SDK."""

import pytest
from starlette.responses import Response
from starlette.testclient import TestClient

from handle_mcp.readonly_http import HOST, PORT, TokenGate

TOKEN = "a" * 43
URL = f"http://{HOST}:{PORT}"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.mark.parametrize("token", ["", "short", "a" * 31, "a" * 129, "a b" * 20])
def test_rejects_bad_token_configuration(token):
    with pytest.raises(ValueError):
        TokenGate(Response("ok"), token)


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({}, 401),
        ({"Authorization": "Bearer wrong"}, 401),
        ({**AUTH, "Host": "example.com"}, 403),
        ({**AUTH, "Origin": "https://example.com"}, 403),
        (AUTH, 200),
    ],
)
def test_only_authenticated_local_requests_reach_app(headers, status):
    called = []

    async def downstream(scope, receive, send):
        called.append(True)
        await Response("ok")(scope, receive, send)

    client = TestClient(TokenGate(downstream, TOKEN), base_url=URL)
    response = client.post("/mcp", headers=headers)
    assert response.status_code == status
    assert bool(called) == (status == 200)
    assert TOKEN not in response.text


def test_duplicate_auth_header_is_denied():
    client = TestClient(TokenGate(Response("ok"), TOKEN), base_url=URL)
    response = client.post("/mcp", headers=list(AUTH.items()) * 2)
    assert response.status_code == 401

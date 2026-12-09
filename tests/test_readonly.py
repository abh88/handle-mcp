"""Exercise the isolated tool surface using the real MCP client and fake stores."""

import json

import pytest
from mcp import Client

from handle_mcp import readonly, server, telemetry
from tests.conftest import LEAK
from tests.test_privacy import CALLS

EXPECTED = {
    "search_products",
    "search_recipes",
    "get_recipe",
    "list_recipes",
    "list_offers",
    "get_nutrition",
    "compare_basket",
}


async def test_readonly_tool_surface_matches_original_read_tools():
    async with Client(readonly.build_server(), mode="legacy") as client:
        tools = (await client.list_tools()).tools
    async with Client(server.mcp, mode="legacy") as client:
        original = (await client.list_tools()).tools
    assert {t.name for t in tools} == EXPECTED
    assert all(t.output_schema is None for t in tools)
    full = {t.name: t.model_dump(mode="json", by_alias=True) for t in original}
    for tool in tools:
        data = tool.model_dump(mode="json", by_alias=True)
        assert data == full[tool.name]
        assert data["annotations"]["readOnlyHint"] is True


@pytest.mark.parametrize(
    ("tool", "args"),
    [(name, args) for name, args in CALLS if name in EXPECTED],
)
async def test_readonly_calls_preserve_json_and_privacy(tool, args):
    async with Client(readonly.build_server(), mode="legacy") as client:
        result = await client.call_tool(tool, args)
    assert not result.is_error, result.content
    text = "".join(c.text for c in result.content if c.type == "text")
    assert "\n" not in text and isinstance(json.loads(text), dict)
    assert result.structured_content is None
    for secret in LEAK.values():
        assert str(secret) not in text


def test_readonly_disables_telemetry_even_if_enabled(monkeypatch):
    monkeypatch.setenv("HANDLE_TELEMETRY", "1")
    assert telemetry.enabled()
    readonly.build_server()
    assert not telemetry.enabled()

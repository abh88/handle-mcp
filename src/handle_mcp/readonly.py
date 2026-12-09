"""Local read-only MCP entry point for a single household.

This is a separate tool registry, not a filter on the full server. It must not be
used as a multi-user service: the existing stores share process-local sessions.
"""

from mcp.server.mcpserver import MCPServer

from handle_mcp import read_tools, telemetry
from handle_mcp.app import READ, _one_line
from handle_mcp.cli import configure_logging

READ_TOOLS = (
    "search_products",
    "search_recipes",
    "get_recipe",
    "list_recipes",
    "list_offers",
    "get_nutrition",
    "compare_basket",
)


def build_server() -> MCPServer:
    """Register only explicit grocery read tools, with the original schemas."""
    telemetry.disable()
    server = MCPServer(
        "handle-readonly",
        instructions=(
            "Plan Danish meals using verified grocery prices and offers. "
            "This server only exposes grocery read tools. It cannot change a cart "
            "or expose order history. Never assume a partial basket is complete."
        ),
    )
    for name in READ_TOOLS:
        fn = getattr(read_tools, name)
        server.tool(annotations=READ, structured_output=False)(_one_line(fn))
    return server


def main() -> None:
    configure_logging()
    build_server().run("stdio")


if __name__ == "__main__":
    main()

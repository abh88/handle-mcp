"""Independent, opt-in Prej MCP server; does not change the default store registry."""

from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from handle_mcp import prej
from handle_mcp.app import READ, _one_line, _out
from handle_mcp.cli import configure_logging
from handle_mcp.stores import StoreError


async def search_prej_prices(
    query: Annotated[
        str, Field(description="Danish product name or brand, up to 200 characters.")
    ] = "",
    chain: Annotated[
        Literal["netto", "lidl", "minkobmand"] | None,
        Field(description="Optional chain filter. Required if the query is empty."),
    ] = None,
    offers_only: Annotated[
        bool, Field(description="Only price rows marked as offers by Prej.")
    ] = False,
    page: Annotated[int, Field(description="Result page, 1-1000.")] = 1,
    limit: Annotated[int, Field(description="Products per page, 1-50.")] = 20,
) -> dict:
    """Find chain-level prices and offers from Prej for Netto, Lidl and Min Købmand.

    One request per call. Results are not a complete assortment, local stock or a
    priced basket. Check last_seen_date, pack, offer dates and membership conditions.
    Do not treat unknown prices as zero. Never assume a shared product ID means an
    identical package or barcode. Public use must credit Prej. No purchases or writes.
    """
    try:
        return _out(
            await prej.search(query, chain=chain, offers_only=offers_only, page=page, limit=limit)
        )
    except StoreError as exc:
        raise ToolError(str(exc)) from None


def build_server() -> MCPServer:
    server = MCPServer("handle-prej", instructions="Read-only Danish chain prices from Prej.")
    server.tool(annotations=READ, structured_output=False)(_one_line(search_prej_prices))
    return server


def main() -> None:
    configure_logging()
    build_server().run("stdio")


if __name__ == "__main__":
    main()

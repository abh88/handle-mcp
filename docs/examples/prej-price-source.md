# Optional Prej price source (experimental)

Data from [Prej](https://prej.dk). This is a separate read-only MCP process
for Netto, Lidl and Min Købmand, not a delivery-store adapter. The existing
handle-mcp server and store registry are unchanged.

The official API documents chain-level price observations, not local stock.
Prices are in integer øre and package quantities belong to the price row.
Product-level barcodes must not be used as evidence of an exact chain match.
Every search makes one request; pagination is explicit. No bulk collection,
persistent cache or automatic retries. Unknown prices stay null.

## Local setup

Read https://prej.dk/vilkaar-api and obtain a personal key at
https://prej.dk/api. Set HANDLE_PREJ_API_KEY securely in the local process
environment; never commit it, share it, or send it in chat. No account is
created by this integration.

```sh
uv sync --locked
uv run python -m handle_mcp.prej_server
```

A compatible local MCP client can launch that command with the configured
environment. The only tool is search_prej_prices. For a named ingredient,
omit chain to search across chains in one provider request, then filter the
returned page to the three target chains. For offers, select a chain and
offers_only=true. A page may miss products, and undated multi-buy coverage
is not guaranteed by the offer filter. Use price rows, never raw product
minimum prices, for like-for-like comparisons.

Prej also offers its own MCP server at https://api.prej.app/mcp. For clients
that support remote OAuth connections, evaluate that first. ChatGPT account
eligibility and secure deployment have not been verified by this PR.

## Limits

Free personal/noncommercial access currently allows 25 calls/day. A
seven-day meal plan can exceed that if every ingredient is searched.
The later planning workflow should use a bounded call budget and surface
partial coverage. Do not rank incomplete baskets, imply local stock, or
apply unknown offer/loyalty conditions. The source prohibits shared keys
and redistribution as an independent dataset; follow current terms.
There is no combined basket optimizer or shopping cart support here.

## Validation

Tests use invented contract examples and httpx.MockTransport, never
live data or credentials. Verify with uv run pytest -q tests/test_prej.py
and the existing full CI. Live verification requires authorized personal
access and is not included in this proposal.

Contract: https://api.prej.app/openapi.json

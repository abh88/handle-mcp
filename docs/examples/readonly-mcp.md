# Read-only MCP prototype

This optional entry point reuses the seven existing grocery read tools in a
separate MCP server. The normal handle-mcp CLI and its tool contract are
unchanged.

## Local development

Run from the checkout after syncing dependencies:

```sh
uv sync
uv run python -m handle_mcp.readonly
```

This is a stdio process, not an HTTP endpoint. Configure a local MCP client to
start the command. No direct ChatGPT connection is implied.

## Scope and limits

- No cart tools, order history or direct delivery-slot/account tools are
  registered. Telemetry is forced off in this dedicated process.
- Grocery data, schemas, matching, pricing and privacy handling are reused.
  Basket comparison may still read delivery terms and store-specific context
  internally; it is not an anonymous-data guarantee.
- The existing retailer authentication requirements still apply. REMA search
  and offers and nemlig offers can work without a login; BilkaToGo needs a login.
- The store registry caches instances and uses process-wide credentials.
  This prototype is for a single trusted household in a dedicated local process,
  not a hosted or multi-user application.

## Validation

```sh
uv run pytest -q tests/test_readonly.py
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
```

The tests use the actual MCP client with the existing fake-store fixtures.
They check the exact allowlist, schema parity, output, privacy and telemetry.

## Remote connection gate

Before adding a network transport, verify the pinned MCP SDK's supported HTTP
transport and current ChatGPT connector requirements. Use authenticated access,
a dedicated service identity, restricted network exposure, timeouts and
concurrency limits. Review outbound URLs and privacy of store errors. Test
unauthenticated requests, session isolation and denial of non-allowlisted tools
over the actual transport. Do not expose the existing shared store instances to
multiple households. Do not deploy until these gates pass.

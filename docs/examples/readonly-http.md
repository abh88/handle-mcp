# Local HTTP validation (experimental)

The dedicated read-only server now has an optional loopback-only Streamable
HTTP harness. It uses the SDK's HTTP transport (verified against the locked
MCP 2.3.0 source), with a separate bearer-token gate, strict Host checking,
no browser Origin header, a 64 KiB request-body limit and disabled access
logging. The default CLI and stdio mode are unchanged.

This is a local development harness, not a production deployment, OAuth
server, or supported ChatGPT connector. Never port-forward it, bind it to a
public interface, or reuse a household process for multiple customers.
The existing read tools may internally use configured retailer sessions
and delivery context. Run with a dedicated OS identity and no retailer
credentials for protocol validation.

## Run locally (POSIX shell)

```sh
uv sync --locked
export HANDLE_READONLY_HTTP_TOKEN="$(uv run python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uv run python -m handle_mcp.readonly_http
```

Connect a compatible local test client to http://127.0.0.1:8765/mcp with the
Authorization header set to Bearer followed by the generated token. Do not
paste the token into chat, Git, URLs, logs or screenshots. Stop the process
and unset the variable when finished.

## Tests

```sh
uv run pytest -q tests/test_readonly.py tests/test_readonly_http_gate.py tests/test_readonly_http_protocol.py
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
```

The standalone gate tests passed locally (11 cases) using installed Starlette,
without the MCP SDK. The real SDK protocol test and full suite have not been
run in that environment. No live retailer requests or remote deployment
were made.

## ChatGPT connection decision

Current official documentation limits custom MCP connections in ChatGPT
to supported Business and Enterprise/Edu workspaces. A personal Plus
subscription alone is not a verified path. Secure MCP Tunnel does not
override workspace eligibility. A public plugin has separate publication,
authentication and retailer-data requirements.

- https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- https://developers.openai.com/api/docs/guides/secure-mcp-tunnels
- https://developers.openai.com/plugins/build/mcp-server

Keep the core server client-independent. Do not expose it remotely before
the actual SDK tests, authentication design, per-user credential isolation
and the intended client eligibility are verified.

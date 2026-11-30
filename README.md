# Cafe24 MCP Read-only

A small MCP server for Cafe24 store operators using Claude Code or another stdio MCP client. It exposes two tools backed by the Cafe24 Admin API.

| Tool | Result |
| --- | --- |
| `list_products` | Product number, name, price, display flag, selling flag |
| `list_orders` | Order ID, date, payment flag, cancellation flag for a required date range |

Both tools use fixed GET endpoints and filter responses to the listed fields. Order IDs can still be sensitive, so use the order tool only with a client and account authorized to handle them.

## Setup

1. Install Python 3.12+ and [uv](https://docs.astral.sh/uv/).
2. Obtain a Cafe24 OAuth access token with only the scopes you need, `mall.read_product` and/or `mall.read_order`. See the [Cafe24 API documentation](https://developers.cafe24.com/docs/en/api/).
3. Set `CAFE24_MALL_ID` to your mall's hostname label and `CAFE24_ACCESS_TOKEN` through your shell or secret manager. Launch the MCP client from that environment. When the token expires, replace it and restart the client.

```sh
git clone https://github.com/joochanyang/cafe24-mcp-readonly.git
cd cafe24-mcp-readonly
claude mcp add --transport stdio cafe24-readonly -- uv run --project "$PWD" "$PWD/server.py"
```

For another MCP client, use the same `uv run` command as its stdio server command.

## Test

```sh
uv run python -m unittest -v
```

The test starts an MCP client in-process and uses a mock Cafe24 API. It checks tool registration, GET-only requests, and response filtering.

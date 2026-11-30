"""Read-only Cafe24 Admin API tools for MCP over stdio."""

import os
import re
from datetime import date
from typing import Annotated

import httpx
from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

Limit = Annotated[int, Field(ge=1, le=100)]
PRODUCT_FIELDS = ("product_no", "product_name", "price", "display", "selling")
ORDER_FIELDS = ("order_id", "order_date", "paid", "canceled")


def create_server(mall_id: str, access_token: str) -> FastMCP:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", mall_id):
        raise ValueError("CAFE24_MALL_ID must be a valid Cafe24 mall hostname label.")
    if not access_token.strip():
        raise ValueError("Set CAFE24_ACCESS_TOKEN to a Cafe24 OAuth access token.")

    base_url = f"https://{mall_id}.cafe24api.com/api/v2/admin"
    server = FastMCP("cafe24-mcp-readonly")
    annotations = ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True
    )

    async def list_resource(resource: str, fields: tuple[str, ...], **params) -> dict:
        try:
            async with httpx.AsyncClient(
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
                follow_redirects=False,
            ) as client:
                response = await client.get(
                    f"{base_url}/{resource}", params={"fields": ",".join(fields), **params}
                )
                response.raise_for_status()
                records = response.json()[resource]
                if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
                    raise ValueError("Unexpected records.")
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(f"Cafe24 returned HTTP {exc.response.status_code}.") from None
        except (httpx.RequestError, ValueError, KeyError, TypeError):
            raise RuntimeError("Cafe24 did not return a valid list response.") from None

        return {resource: [{k: row[k] for k in fields if k in row} for row in records]}

    @server.tool(annotations=annotations)
    async def list_products(limit: Limit = 20) -> dict:
        """List product numbers, names, prices, and display and selling flags."""
        return await list_resource("products", PRODUCT_FIELDS, limit=limit)

    @server.tool(annotations=annotations)
    async def list_orders(start_date: date, end_date: date, limit: Limit = 20) -> dict:
        """List order IDs, dates, and payment and cancellation flags in a date range."""
        if start_date > end_date:
            raise ValueError("start_date must be on or before end_date.")
        return await list_resource(
            "orders", ORDER_FIELDS, start_date=start_date.isoformat(),
            end_date=end_date.isoformat(), limit=limit,
        )

    return server


if __name__ == "__main__":
    create_server(os.getenv("CAFE24_MALL_ID", ""), os.getenv("CAFE24_ACCESS_TOKEN", "")).run()

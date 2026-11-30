import asyncio
import unittest
from unittest.mock import patch

import httpx
from fastmcp import Client

from server import create_server


class ReadOnlyServerTest(unittest.TestCase):
    def test_only_fixed_get_tools_and_allowlisted_fields(self):
        requests = []

        def upstream(request):
            requests.append(request)
            self.assertEqual(request.headers["Authorization"], "Bearer fake-test-token")
            resource = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(200, json={
                resource: [{
                    "product_no": 1, "order_id": "test-order",
                    "order_date": "2026-01-01", "buyer": {"name": "Synthetic Buyer"},
                    "unexpected": "synthetic",
                }]
            })

        async def run():
            server = create_server("example-shop", "fake-test-token")
            async with Client(server) as client:
                tools = {tool.name: tool for tool in await client.list_tools()}
                self.assertEqual(set(tools), {"list_products", "list_orders"})
                self.assertTrue(all(tool.annotations.readOnlyHint for tool in tools.values()))
                products = await client.call_tool("list_products", {"limit": 2})
                orders = await client.call_tool("list_orders", {
                    "start_date": "2026-01-01", "end_date": "2026-01-02",
                })
                self.assertEqual(products.data, {"products": [{"product_no": 1}]})
                self.assertEqual(orders.data, {"orders": [{
                    "order_id": "test-order", "order_date": "2026-01-01",
                }]})

        original = httpx.AsyncClient
        with patch("server.httpx.AsyncClient", side_effect=lambda **kwargs: original(
            transport=httpx.MockTransport(upstream), **kwargs
        )):
            asyncio.run(run())
        self.assertEqual([r.method for r in requests], ["GET", "GET"])
        self.assertEqual([r.url.path for r in requests], [
            "/api/v2/admin/products", "/api/v2/admin/orders",
        ])
        self.assertTrue(all(r.url.host == "example-shop.cafe24api.com" for r in requests))
        self.assertEqual(requests[0].url.params["limit"], "2")
        self.assertEqual(requests[1].url.params["start_date"], "2026-01-01")

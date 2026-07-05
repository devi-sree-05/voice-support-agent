"""
mcp_server.py - MCP Server for the Electronics Shop

Exposes 3 tools over stdio transport using the official MCP Python SDK.
Each tool calls the shop backend REST API (localhost:8000).

Run standalone for testing:
    python mcp_server.py

In production: spawned as a subprocess by mcp_client.py
"""

import asyncio
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

SHOP_API = "http://localhost:8000"

# ── MCP Server instance ───────────────────────────────────────────────────────
server = Server("electronics-shop")


# ── Tool definitions ──────────────────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_products",
            description=(
                "Search for electronics products by name, brand, or category. "
                "Use this when the customer asks what products are available, "
                "wants recommendations, or is browsing a category."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search term e.g. 'wireless mouse', 'Audio', 'Sony'"
                    }
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="get_product_details",
            description=(
                "Get full details of a product including price, description, "
                "brand, and stock. Use when customer asks about price or "
                "details of a specific product."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Product name or search term to look up"
                    }
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="check_stock",
            description=(
                "Check if a product is in stock and how many units are available. "
                "Use when customer asks about availability or stock levels."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Product name to check stock for"
                    }
                },
                "required": ["query"]
            }
        ),
    ]


# ── Tool implementations ──────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    query = arguments.get("query", "").strip()

    async with httpx.AsyncClient(timeout=10.0) as client:

        if name == "search_products":
            result = await _search_products(client, query)

        elif name == "get_product_details":
            result = await _get_product_details(client, query)

        elif name == "check_stock":
            result = await _check_stock(client, query)

        else:
            result = f"Unknown tool: {name}"

    return [types.TextContent(type="text", text=result)]


# ── API helpers ───────────────────────────────────────────────────────────────

async def _search_products(client: httpx.AsyncClient, query: str) -> str:
    """Search products and return a formatted summary."""
    try:
        res = await client.get(f"{SHOP_API}/products/search", params={"q": query})
        res.raise_for_status()
        data = res.json()

        products = data.get("results", [])
        if not products:
            return f"No products found for '{query}'."

        # Return top 3 results
        lines = [f"Found {data['total']} product(s) matching '{query}':"]
        for p in products[:3]:
            stock_label = f"{p['stock']} in stock" if p['stock'] > 0 else "out of stock"
            lines.append(
                f"- {p['name']} by {p.get('brand','N/A')} | "
                f"₹{p['price']:,.0f} | {stock_label}"
            )
        if data['total'] > 3:
            lines.append(f"...and {data['total'] - 3} more.")

        return "\n".join(lines)

    except Exception as e:
        return f"Error searching products: {e}"


async def _get_product_details(client: httpx.AsyncClient, query: str) -> str:
    """Search for product and return full details of best match."""
    try:
        res = await client.get(f"{SHOP_API}/products/search", params={"q": query})
        res.raise_for_status()
        data = res.json()

        products = data.get("results", [])
        if not products:
            return f"No product found matching '{query}'."

        # Get full details of best match
        best = products[0]
        detail_res = await client.get(f"{SHOP_API}/products/{best['id']}")
        detail_res.raise_for_status()
        p = detail_res.json()

        stock_label = f"{p['stock']} units in stock" if p['stock'] > 0 else "currently out of stock"

        return (
            f"Product: {p['name']}\n"
            f"Brand: {p.get('brand', 'N/A')}\n"
            f"Category: {p['category']}\n"
            f"Price: ₹{p['price']:,.0f}\n"
            f"Stock: {stock_label}\n"
            f"Description: {p.get('description', 'N/A')}\n"
            f"SKU: {p.get('sku', 'N/A')}"
        )

    except Exception as e:
        return f"Error getting product details: {e}"


async def _check_stock(client: httpx.AsyncClient, query: str) -> str:
    """Check stock level for a product."""
    try:
        # First search to find the product ID
        res = await client.get(f"{SHOP_API}/products/search", params={"q": query})
        res.raise_for_status()
        data = res.json()

        products = data.get("results", [])
        if not products:
            return f"No product found matching '{query}'."

        best = products[0]

        # Then check stock specifically
        stock_res = await client.get(f"{SHOP_API}/stock/{best['id']}")
        stock_res.raise_for_status()
        s = stock_res.json()

        if s["in_stock"]:
            return (
                f"{s['product_name']} is IN STOCK. "
                f"{s['stock']} units available."
            )
        else:
            return f"{s['product_name']} is currently OUT OF STOCK."

    except Exception as e:
        return f"Error checking stock: {e}"


# ── Entry point ───────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
"""
mcp_client.py - MCP Client for the Voice Agent

Spawns mcp_server.py as a subprocess (stdio transport) and sends
tool calls decided by the intent router.

Usage:
    result = await call_mcp_tool("search_products", {"query": "wireless mouse"})
"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

# Path to the MCP server script
MCP_SERVER_SCRIPT = str(Path(__file__).parent / "mcp_server.py")


async def call_mcp_tool(tool_name: str, params: dict) -> str:
    """
    Spawn the MCP server, call one tool, return the text result, and exit.

    This is a short-lived connection per request — simple and reliable
    for a POC without persistent subprocess management.
    """
    server_params = StdioServerParameters(
        command=sys.executable,          # same python that runs the voice agent
        args=[MCP_SERVER_SCRIPT],
        env=None
    )

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                # Initialise the MCP session
                await session.initialize()

                # Call the tool
                result = await session.call_tool(tool_name, params)

                # Extract text from result content blocks
                text_parts = []
                for block in result.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)

                return "\n".join(text_parts) if text_parts else "No result returned."

    except Exception as e:
        print(f"[MCP Client] Error calling tool '{tool_name}': {e}")
        return f"Could not reach the shop system right now. Error: {e}"
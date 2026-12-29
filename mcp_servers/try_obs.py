"""Asks server 1 for the checkout logs and metrics."""
import asyncio

from mcp import Client

async def main():
    async with Client("http://127.0.0.1:8001/mcp") as client:
        print("MCP version:", client.protocol_version)
        tools = await client.list_tools()
        print("Tools:", [t.name for t in tools.tools])
        for name in ("get_logs", "get_metrics"):
            result = await client.call_tool(name, {"service": "checkout-api"})
            print(f"\n{name}:", result.structured_content)
        result = await client.call_tool("get_logs", {"service": "fake-api"})
        print("\nUnknown service gives an error:", result.is_error)

asyncio.run(main())

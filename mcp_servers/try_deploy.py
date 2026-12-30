"""Tries server 2: one read, one good rollback and three that must be refused."""
import asyncio

from mcp import Client

ROLLBACKS = [
    ("Good request", "checkout-api", "2.4.0", "Abinash"),
    ("No name", "checkout-api", "2.4.0", ""),
    ("Wrong version", "checkout-api", "1.0.0", "Abinash"),
    ("Nothing to undo", "partner-gateway", "5.9.0", "Abinash"),
]

async def main():
    async with Client("http://127.0.0.1:8002/mcp") as client:
        result = await client.call_tool("list_deploys", {"service": "checkout-api"})
        print("list_deploys:", result.structured_content)
        for label, service, version, name in ROLLBACKS:
            result = await client.call_tool("rollback", {
                "service": service, "to_version": version, "approver_name": name})
            print(f"\n{label}: {result.content[0].text}")

asyncio.run(main())

"""Reads the expert's Agent Card, then gives it four tasks."""
import asyncio

import httpx
from a2a.client import A2ACardResolver, create_client
from a2a.helpers import get_artifact_text, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState

URL = "http://127.0.0.1:8003"

async def main():
    async with httpx.AsyncClient() as http:
        card = await A2ACardResolver(http, URL).get_agent_card()
    print("Agent Card:", card.name, "|", card.skills[0].name)

    client = await create_client(card)
    for service in ("orders-db-api", "billing-api", "catalog-api", "checkout-api"):
        message = new_text_message(f"{service}: Investigate slow queries", role=Role.ROLE_USER)
        async for event in client.send_message(SendMessageRequest(message=message)):
            if event.HasField("task"):
                print(f"\n{service}: {TaskState.Name(event.task.status.state)}")
                print("  ", get_artifact_text(event.task.artifacts[0]))
    await client.close()

asyncio.run(main())
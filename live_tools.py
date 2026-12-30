"""Connects the detective to the real servers. Same names and answers as the old fakes."""
import asyncio

from a2a.client import create_client
from a2a.helpers import get_artifact_text, new_text_message
from a2a.types import Role, SendMessageRequest
from mcp import Client

OBSERVABILITY = "http://127.0.0.1:8001/mcp"
DEPLOY = "http://127.0.0.1:8002/mcp"
DB_EXPERT = "http://127.0.0.1:8003"

# ---------- MCP ----------
async def _ask_mcp(url, tool, arguments):
    async with Client(url) as client:
        return await client.call_tool(tool, arguments)

def _read(url, tool, service):
    result = asyncio.run(_ask_mcp(url, tool, {"service": service}))
    if result.is_error:
        raise RuntimeError(result.content[0].text)
    return result.structured_content

def get_logs(service, since=None):
    return _read(OBSERVABILITY, "get_logs", service)["result"]

def get_metrics(service):
    return _read(OBSERVABILITY, "get_metrics", service)

def list_deploys(service):
    return _read(DEPLOY, "list_deploys", service)["result"]

def rollback(service, to_version, approver_name):
    result = asyncio.run(_ask_mcp(DEPLOY, "rollback", {
        "service": service, "to_version": to_version or "", "approver_name": approver_name}))
    return result.content[0].text  # says "rolled back" or "Refused"

# ---------- A2A ----------
async def _ask_expert(service, question):
    client = await create_client(DB_EXPERT)
    try:
        message = new_text_message(f"{service}: {question}", role=Role.ROLE_USER)
        async for event in client.send_message(SendMessageRequest(message=message)):
            if event.HasField("task") and event.task.artifacts:
                return get_artifact_text(event.task.artifacts[0])
    finally:
        await client.close()
    raise RuntimeError("The database expert returned no findings")

def ask_db_agent(service, question):
    return {"findings": asyncio.run(_ask_expert(service, question)), "status": "completed"}

if __name__ == "__main__":
    print("Logs:", get_logs("checkout-api"))
    print("\nMetrics:", get_metrics("checkout-api"))
    print("\nDeploys:", list_deploys("checkout-api"))
    print("\nRollback:", rollback("checkout-api", "2.4.0", "Abinash"))
    print("\nDatabase expert:", ask_db_agent("orders-db-api", "Investigate slow queries"))

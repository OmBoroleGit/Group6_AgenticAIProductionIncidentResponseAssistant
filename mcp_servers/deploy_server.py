"""MCP server 2: deploys. list_deploys only reads, rollback makes a change."""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers.incident_data import find_incident

mcp = MCPServer("deploy")

def _deploys(service: str) -> list[dict]:
    incident = find_incident(service)
    if incident is None:
        raise ToolError(f"Unknown service: {service}")
    return incident["deploys"]

@mcp.tool()
def list_deploys(service: str) -> list[dict[str, str]]:
    """READ: return the recent updates for a service."""
    return _deploys(service)

@mcp.tool()
def rollback(service: str, to_version: str, approver_name: str) -> str:
    """WRITE: go back to the previous version. Needs the approver's name."""
    if not approver_name.strip():
        raise ToolError("Refused: no approver name")
    deploys = _deploys(service)
    if not deploys:
        raise ToolError(f"Refused: {service} has no recent update to undo")
    previous = deploys[-1]["previous_version"]
    if to_version != previous:
        raise ToolError(f"Refused: the previous version is {previous}, not {to_version}")
    return f"[SIMULATED] rolled back {service} to {to_version} (approved by {approver_name})"

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8002)

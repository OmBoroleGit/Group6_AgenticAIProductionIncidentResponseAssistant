"""MCP server 1: logs and metrics. Read only."""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers.incident_data import find_incident

mcp = MCPServer("observability")

def _incident(service: str) -> dict:
    incident = find_incident(service)
    if incident is None:
        raise ToolError(f"Unknown service: {service}")
    return incident

@mcp.tool()
def get_logs(service: str) -> list[str]:
    """Return the recent log lines for a service."""
    return _incident(service)["logs"]

@mcp.tool()
def get_metrics(service: str) -> dict[str, list[int | float]]:
    """Return the health readings for a service, oldest first."""
    return _incident(service)["metrics"]

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8001)

"""Starts all three servers in one terminal. Press Ctrl+C to stop them."""
import subprocess
import sys

SERVERS = ["mcp_servers.obs_server", "mcp_servers.deploy_server", "db_agent.server"]

processes = [subprocess.Popen([sys.executable, "-m", name]) for name in SERVERS]
try:
    for process in processes:
        process.wait()
except KeyboardInterrupt:
    pass
finally:
    for process in processes:
        process.terminate()

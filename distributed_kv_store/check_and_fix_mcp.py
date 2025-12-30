
import sys
import socket
import importlib.util
import os

# --- Configuration ---
MCP_SERVER_FILENAME = "mcp_server.py"
INSPECTOR_PORT = 6274

# --- The "Perfect" mcp_server.py Content ---
# This version is minimalist and designed to be compatible with recent fastmcp changes.
PERFECT_MCP_SERVER_CODE = """
import asyncio
from typing import Any, Dict, List
from fastmcp import FastMCP
from fastapi import BackgroundTasks, HTTPException

# --- Graceful Imports of Your Project Logic ---
try:
    from coordinator import coordinator_get, coordinator_set
    from gossip import GossipManager
    gossip_manager = GossipManager()
except ImportError:
    print("WARNING: Could not import project modules. Running in offline mock mode.")
    gossip_manager = None
    async def coordinator_get(key, bg_tasks, g_manager): return {"error": "Coordinator not available"}
    async def coordinator_set(key, req, g_manager): return {"error": "Coordinator not available"}

# --- Core Objects ---
mcp = FastMCP(name="Manager")
background_tasks = BackgroundTasks()

class MockRequest:
    def __init__(self, json_payload: Dict[str, Any]):
        self._json_payload = json_payload
    async def json(self) -> Dict[str, Any]:
        return self._json_payload

# --- AI Tools ---
@mcp.tool()
async def inspect_cluster() -> Dict[str, str]:
    '''Provides a real-time health summary of the entire cluster.'''
    if not gossip_manager:
        return {"error": "GossipManager is not running."}
    return {node_id: state['status'] for node_id, state in gossip_manager.get_node_states_as_dict().items()}

@mcp.tool()
async def data_read(key: str) -> str:
    '''Reads a value from the distributed cluster by its key.'''
    result = await coordinator_get(key, background_tasks, gossip_manager)
    return str(result)

@mcp.tool()
async def data_write(key: str, value: str) -> str:
    '''Writes a value to the cluster with N=3 replication.'''
    try:
        import json
        actual_value = json.loads(value)
    except json.JSONDecodeError:
        actual_value = value
    mock_request = MockRequest(json_payload={"value": actual_value, "vector_clock": {}})
    result = await coordinator_set(key, mock_request, gossip_manager)
    return f"Write Success: {result}"

# --- Main Execution Block ---
if __name__ == "__main__":
    if gossip_manager:
        # This is a simple way to run a background task that is compatible
        # with how mcp.run() takes over the main thread.
        # We start the task and immediately proceed to the blocking run() call.
        loop = asyncio.get_event_loop()
        loop.create_task(gossip_manager.gossip())
        print("Gossip background task scheduled.")
    
    print("Starting AI Manager for Distributed KV Store...")
    mcp.run()
"""

def print_header(title):
    print("\n" + "="*80)
    print(f"// {title.upper()}")
    print("="*80)

def check_fastmcp_installed():
    print_header("1. Checking 'fastmcp' Installation")
    spec = importlib.util.find_spec("fastmcp")
    if spec is None:
        print("❌ CRITICAL: 'fastmcp' is NOT installed in the current Python environment.")
        print(f"   Please run: pip install fastmcp")
        return False
    else:
        print(f"✅ SUCCESS: 'fastmcp' is installed. (Location: {spec.origin})")
        return True

def get_python_path():
    print_header("2. Finding Python Executable Path for MCP Inspector")
    path = sys.executable
    print(f"✅ SUCCESS: Your Python executable path is:")
    print(f"   {path}")
    print("\n   ==> INSTRUCTION: Copy this exact path into the 'Command' field in the MCP Inspector.")
    return path

def check_inspector_port():
    print_header(f"3. Checking Port {INSPECTOR_PORT} for MCP Inspector")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", INSPECTOR_PORT))
        print(f"✅ SUCCESS: Port {INSPECTOR_PORT} appears to be free and available.")
    except OSError:
        print(f"⚠️ WARNING: Port {INSPECTOR_PORT} is currently in use by another application.")
        print("   If the MCP Inspector fails to start, this is the likely cause. Please close the other application.")

def write_perfect_mcp_server_file():
    print_header(f"4. Writing 'Perfect' {MCP_SERVER_FILENAME}")
    try:
        with open(MCP_SERVER_FILENAME, "w") as f:
            f.write(PERFECT_MCP_SERVER_CODE)
        print(f"✅ SUCCESS: '{MCP_SERVER_FILENAME}' has been created/overwritten with a known-good configuration.")
    except IOError as e:
        print(f"❌ CRITICAL: Could not write to '{MCP_SERVER_FILENAME}'. Please check file permissions. Error: {e}")

def explain_proxy_token():
    print_header("5. Explaining the 'Proxy Token' Field")
    print("The 'Proxy Token' field in the MCP Inspector is for connecting to a remote or cloud-hosted MCP server that requires authentication. It is NOT used for local development.")
    print("\n   ==> INSTRUCTION: Leave the 'Proxy Token' field completely EMPTY.")

def final_instructions(python_path):
    print_header("6. Final Command to Run")
    print("Use the following command in your terminal to launch the Inspector:")
    inspector_command = f'npx @modelcontextprotocol/inspector "{python_path}" {MCP_SERVER_FILENAME}'
    print(f"\n   {inspector_command}\n")
    print("Then, open your browser to the URL it provides (usually http://localhost:6274).")

def diagnose_and_fix():
    """Runs the full diagnostic and fix process."""
    if not check_fastmcp_installed():
        return # Stop if the library isn't even installed
    
    python_path = get_python_path()
    check_inspector_port()
    write_perfect_mcp_server_file()
    explain_proxy_token()
    final_instructions(python_path)

if __name__ == "__main__":
    diagnose_and_fix()

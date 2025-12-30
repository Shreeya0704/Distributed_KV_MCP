import asyncio
import httpx
import json # <--- Add this line here!
from typing import Any, Dict, List

from fastmcp import FastMCP
from fastapi import BackgroundTasks, HTTPException

# --- Graceful Imports ---
try:
    from coordinator import coordinator_get # Still used by data_read
    from gossip import GossipManager
    from hashing import ConsistentHashRing
    import globals
except ImportError as e:
    print(f"CRITICAL ERROR: Failed to import project modules. Details: {e}")
    exit(1)

# --- Host-Aware Network Configuration ---
HOST_PORTS = {
    "node-1": 8001,
    "node-2": 8002,
    "node-3": 8003,
    "node-4": 8004,
    "node-5": 8005,
}
NODE_IDS = list(HOST_PORTS.keys())

# --- Re-initialize Globals for Host Context ---
# This ensures that any imported logic uses the correct host-based config.
globals.CLUSTER_NODES = NODE_IDS
globals.hash_ring = ConsistentHashRing(nodes=NODE_IDS)
gossip_manager = GossipManager()

def get_host_url(node_id: str) -> str:
    port = HOST_PORTS.get(node_id)
    return f"http://localhost:{port}"

globals.get_node_url = get_host_url


# --- Core Application Objects ---
mcp = FastMCP(name="DistributedSystemsManager")
background_tasks = BackgroundTasks() # Mock for data_read


# --- AI Tools ---

@mcp.tool()
async def inspect_cluster() -> Dict[str, str]:
    """
    Directly checks the health of all 5 nodes by pinging their /health
    endpoints. Uses a 1-second timeout for each node.
    """
    health_status = {}
    async with httpx.AsyncClient() as client:
        for node_id in NODE_IDS:
            try:
                url = get_host_url(node_id)
                response = await client.get(f"{url}/health", timeout=1.0)
                if response.status_code == 200:
                    health_status[node_id] = "alive"
                else:
                    health_status[node_id] = f"unhealthy (Status: {response.status_code})"
            except (httpx.ConnectError, httpx.TimeoutException):
                health_status[node_id] = "unreachable"
    return health_status

@mcp.tool()
async def data_read(key: str) -> str:
    """Reads a value from the distributed cluster by its key."""
    # This still uses the coordinator, which may have issues.
    # The primary fix is in data_write as requested.
    result = await coordinator_get(key, background_tasks, gossip_manager)
    return str(result)

@mcp.tool()
async def data_write(key: str, value: str) -> str:
    """
    Simulates a quorum-based write across a distributed cluster.
    Enforces a replication factor of N=5 and a write quorum of W=3.
    """
    # 1. Find the responsible nodes
    preference_list = globals.hash_ring.get_preference_list(key, globals.REPLICATION_FACTOR_N)
    print(f"Data Write for key '{key}': Preference list is {preference_list}")

    # 2. Prepare payload with a new vector clock
    try:
        actual_value = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        actual_value = value
    
    # For a new write from the AI, we start a new clock history.
    payload = {
        "value": actual_value,
        "vector_clock": {"cluster_manager": 1} # Start a new clock
    }

    # 3. Create parallel write tasks directly to the /storage endpoint
    async with httpx.AsyncClient() as client:
        write_tasks = []
        for node_id in preference_list:
            url = get_host_url(node_id)
            task = client.put(f"{url}/storage/{key}", json=payload, timeout=2.0)
            write_tasks.append(task)
        
        # Use asyncio.gather to run all writes in parallel
        results = await asyncio.gather(*write_tasks, return_exceptions=True)

    # 4. Count successes and check for quorum
    successful_writes = 0
    for res in results:
        if isinstance(res, httpx.Response) and res.status_code == 200:
            successful_writes += 1
        else:
            # Log the error for debugging
            print(f"A write failed or returned an error: {res}")
            
    # 5. Return final status
    if successful_writes >= globals.WRITE_QUORUM_W:
        return f"Success: Quorum of {globals.WRITE_QUORUM_W} met. {successful_writes}/{len(preference_list)} nodes responded OK."
    else:
        return f"Failure: Quorum not met. Required {globals.WRITE_QUORUM_W}, but only got {successful_writes} successful writes."


# --- Main Execution Block ---

if __name__ == "__main__":
    print("Starting AI Manager with Self-Contained Write Logic...")
    loop = asyncio.get_event_loop()
    loop.create_task(gossip_manager.gossip())    
    mcp.run()
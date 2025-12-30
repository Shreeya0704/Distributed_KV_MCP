import httpx
from typing import List, Any, Dict

from globals import NODE_ID, get_node_url, kv_store, http_client

async def write_to_node(node_id: str, key: str, value_with_vc: dict, successful_nodes: list, failed_nodes: list):
    """Attempts to write data to a single node and records the outcome."""
    try:
        if node_id == NODE_ID:
            # Local write
            kv_store.set(key, value_with_vc['value'], value_with_vc['vector_clock'])
            successful_nodes.append(node_id)
        else:
            # Remote write
            target_url = get_node_url(node_id)
            response = await http_client.put(f"{target_url}/storage/{key}", json=value_with_vc, timeout=3.0)
            response.raise_for_status() # Raise an exception for non-2xx status codes
            successful_nodes.append(node_id)
    except Exception:
        failed_nodes.append(node_id)

async def read_from_node(node_id: str, key: str) -> Dict | None:
    """
    Reads a key from a single node, returning the data or None on failure.
    This function is designed to be called concurrently.
    """
    try:
        if node_id == NODE_ID:
            data = kv_store.get(key)
            if data:
                value, vc = data
                return {"value": value, "vector_clock": vc, "node": node_id}
        else:
            target_url = get_node_url(node_id)
            response = await http_client.get(f"{target_url}/storage/{key}", timeout=3.0)
            if response.status_code == 200:
                return response.json()
            # Any other status code is treated as a failure for this node
    except Exception as e:
        print(f"Node {node_id} unreachable or failed during read for key '{key}', trying next replica... Error: {e}")
    
    return None

async def read_repair(key: str, latest_value: Dict, pref_list: List[str], node_responses: List[Dict]):
    """Asynchronously updates stale nodes with the latest value."""
    latest_vc = latest_value['vector_clock']
    nodes_with_latest_version = {r['node'] for r in node_responses if r['vector_clock'] == latest_vc}
    
    for node_id in pref_list:
        if node_id not in nodes_with_latest_version:
            print(f"Read Repair: Updating stale node {node_id} for key {key}")
            try:
                if node_id == NODE_ID:
                    kv_store.set(key, latest_value['value'], latest_vc)
                else:
                    target_url = get_node_url(node_id)
                    await http_client.put(f"{target_url}/storage/{key}", json=latest_value, timeout=3.0)
            except Exception as e:
                print(f"Read Repair failed for node {node_id}: {e}")

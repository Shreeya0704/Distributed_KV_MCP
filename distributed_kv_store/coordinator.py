from fastapi import HTTPException, Request, BackgroundTasks
from typing import List, Any, Dict
import asyncio
import httpx

from vector_clock import VectorClockManager
from replication import write_to_node, read_from_node, read_repair
from globals import REPLICATION_FACTOR_N, WRITE_QUORUM_W, READ_QUORUM_R, CLUSTER_NODES, NODE_ID, get_node_url, hash_ring, http_client
from gossip import GossipManager

async def coordinator_set(key: str, request: Request, gossip_manager: GossipManager):
    client_data = await request.json()
    value = client_data.get("value")
    client_vc = client_data.get("vector_clock", {})

    # 1. Find preference list for the key
    preference_list = hash_ring.get_preference_list(key, REPLICATION_FACTOR_N)
    
    # 2. Increment vector clock for this new value
    new_vc = VectorClockManager.increment(client_vc, NODE_ID)
    value_with_vc = {"value": value, "vector_clock": new_vc}

    # 3. Perform parallel writes to nodes in the preference list
    successful_nodes = []
    failed_nodes = []
    
    write_tasks = [
        write_to_node(node, key, value_with_vc, successful_nodes, failed_nodes)
        for node in preference_list
    ]
    await asyncio.gather(*write_tasks)

    # 4. Handle hinted handoff for any nodes that failed
    if failed_nodes:
        alive_nodes = gossip_manager.get_alive_nodes()
        # Find a healthy node to store the hint, excluding self and nodes already in the pref list
        handoff_candidates = [n for n in alive_nodes if n not in preference_list]
        
        if handoff_candidates:
            handoff_node = handoff_candidates[0] # Simple strategy: pick the first available
            for failed_node in failed_nodes:
                print(f"Write to {failed_node} failed. Performing hinted handoff via {handoff_node}")
                try:
                    hint_url = get_node_url(handoff_node)
                    await http_client.post(f"{hint_url}/hints", json={
                        "key": key, "value": value_with_vc, "target_node": failed_node
                    }, timeout=3.0)
                    # A successful handoff counts as a successful write for quorum purposes
                    successful_nodes.append(failed_node)
                except Exception as e:
                    print(f"Hinted handoff failed for {failed_node}: {e}")

    # 5. Check for write quorum
    if len(successful_nodes) >= WRITE_QUORUM_W:
        return value_with_vc
    else:
        # Not enough writes succeeded, even with hints.
        raise HTTPException(status_code=500, detail=f"Write failed: Quorum not met. Required {WRITE_QUORUM_W}, got {len(successful_nodes)}.")

async def coordinator_get(key: str, background_tasks: BackgroundTasks, gossip_manager: GossipManager):
    """
    Coordinates a distributed read operation for a given key.
    - Gathers reads from all nodes in the key's preference list.
    - Handles node failures gracefully.
    - Fails if a read quorum (R) cannot be achieved.
    - Performs conflict resolution using vector clocks.
    - Triggers read repair for stale nodes.
    """
    preference_list = hash_ring.get_preference_list(key, REPLICATION_FACTOR_N)
    
    # Concurrently read from all nodes in the preference list
    read_tasks = [read_from_node(node, key) for node in preference_list]
    results = await asyncio.gather(*read_tasks)
    
    # Filter out nodes that failed to respond
    valid_responses = [res for res in results if res is not None]
    
    # Check if we have enough responses to satisfy the read quorum
    if len(valid_responses) < READ_QUORUM_R:
        raise HTTPException(
            status_code=503, # Service Unavailable
            detail=f"Read failed: Quorum not met. Required {READ_QUORUM_R}, but only got {len(valid_responses)} responses from {preference_list}."
        )

    # Vector Clock comparison and conflict resolution to find the most recent value(s)
    latest_versions = []
    for r1 in valid_responses:
        is_dominated = False
        for r2 in valid_responses:
            if r1 is r2: continue
            # If r1's clock is an ancestor of r2's clock, r1 is not the latest
            if VectorClockManager.compare(r1['vector_clock'], r2['vector_clock']) == 'less_than':
                is_dominated = True
                break
        if not is_dominated:
            latest_versions.append(r1)
    
    # Deduplicate versions that might have identical vector clocks
    final_results = list({str(v['vector_clock']): v for v in latest_versions}.values())

    # If we resolved to a single, latest version, perform read repair in the background
    if len(final_results) == 1:
        latest_value = final_results[0]
        # Pass the original list of all valid responses to know which nodes have which versions
        background_tasks.add_task(read_repair, key, latest_value, preference_list, valid_responses)

    return final_results

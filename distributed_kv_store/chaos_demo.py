
import requests
import time
import random
import os
import hashlib
import bisect
from typing import List, Dict

# --- Configuration ---
COORDINATOR_URL = "http://localhost:8001/kv" 
CLUSTER_NODES = ["node-1", "node-2", "node-3", "node-4", "node-5"]
TARGET_NODE_FOR_CHAOS = "node-3"
TARGET_CONTAINER_NAME = "distributed_kv_store-node-3-1" # Default docker-compose name

# --- Utility Functions (Hashing logic copied for standalone script) ---

def _hash(key: str) -> int:
    """Hashes a string key to an integer."""
    return int(hashlib.md5(key.encode('utf-8')).hexdigest(), 16)

def get_primary_node_for_key(key: str, ring: Dict[int, str], sorted_keys: List[int]) -> str:
    """Finds the primary physical node responsible for a given key."""
    if not ring:
        return None
    h = _hash(key)
    idx = bisect.bisect_right(sorted_keys, h)
    if idx == len(sorted_keys):
        idx = 0
    return ring[sorted_keys[idx]]

def build_ring() -> (Dict[int, str], List[int]):
    """Builds a consistent hash ring to find which node a key belongs to."""
    vnodes_per_node = 128
    ring = {}
    sorted_keys = []
    for node in CLUSTER_NODES:
        for i in range(vnodes_per_node):
            vnode_key = f"{node}:{i}"
            h = _hash(vnode_key)
            ring[h] = node
            bisect.insort(sorted_keys, h)
    return ring, sorted_keys


# --- BOLD PRINTER ---
def print_bold(text):
    print("\n" + "#" * 80)
    print(f"#\033[1m {text.center(76)} \033[0m#")
    print("#" * 80 + "\n")

# --- Demo Script ---

def run_chaos_demo():
    """Runs the full chaos demo sequence."""
    
    # --- 1. Load Phase ---
    print_bold("PHASE 1: LOAD - Writing 100 unique keys to the cluster...")
    written_keys = []
    for i in range(100):
        key = f"chaos-key:{i}"
        value = f"random-value-{random.randint(1000, 9999)}"
        try:
            response = requests.put(f"{COORDINATOR_URL}/{key}", json={"value": value})
            response.raise_for_status()
            print(f"  OK: Wrote '{key}'")
            written_keys.append(key)
        except requests.exceptions.RequestException as e:
            print(f"  ERROR: Failed to write '{key}': {e}")
        time.sleep(0.05)

    # --- 2. Verification Phase ---
    print_bold("PHASE 2: VERIFICATION - Reading a sample of 5 keys...")
    if len(written_keys) < 5:
        print("  Could not verify, not enough keys were written in phase 1.")
    else:
        for key in random.sample(written_keys, 5):
            try:
                response = requests.get(f"{COORDINATOR_URL}/{key}")
                response.raise_for_status()
                print(f"  OK: Read '{key}' successfully. Data: {response.json()}")
            except requests.exceptions.RequestException as e:
                print(f"  ERROR: Failed to read '{key}': {e}")

    # --- 3. Chaos Phase ---
    print_bold(f"PHASE 3: CHAOS - Finding a key on '{TARGET_NODE_FOR_CHAOS}' and killing the node...")
    
    # Find a key that belongs to our target node
    ring, sorted_keys = build_ring()
    key_on_target_node = None
    for i in range(10000): # Search for a key that maps to the target
        key = f"test-key-for-chaos-{i}"
        primary_node = get_primary_node_for_key(key, ring, sorted_keys)
        if primary_node == TARGET_NODE_FOR_CHAOS:
            key_on_target_node = key
            break
            
    if not key_on_target_node:
        print(f"  Could not find a key for node {TARGET_NODE_FOR_CHAOS}. Aborting chaos phase.")
        return

    # Write this specific key to the cluster first
    try:
        requests.put(f"{COORDINATOR_URL}/{key_on_target_node}", json={"value": "data-for-resilience-test"}).raise_for_status()
        print(f"  OK: Wrote special key '{key_on_target_node}' which maps to '{TARGET_NODE_FOR_CHAOS}'.")
    except requests.exceptions.RequestException as e:
        print(f"  ERROR: Failed to write special key '{key_on_target_node}': {e}")
        return

    # Kill the container
    print(f"  EXECUTING: docker stop {TARGET_CONTAINER_NAME}")
    os.system(f"docker stop {TARGET_CONTAINER_NAME}")
    time.sleep(5) # Give a moment for the system to react

    # --- 4. Resilience Test ---
    print_bold(f"PHASE 4: RESILIENCE - Reading '{key_on_target_node}' from the degraded cluster...")
    
    read_successful = False
    try:
        response = requests.get(f"{COORDINATOR_URL}/{key_on_target_node}")
        response.raise_for_status()
        data = response.json()
        print(f"  OK: Successfully read data from a replicated node!")
        print(f"  Data: {data}")
        if data:
            read_successful = True
    except requests.exceptions.RequestException as e:
        print(f"  ERROR: Failed to read '{key_on_target_node}' after node failure: {e}")

    # --- 5. Report Phase ---
    print_bold("PHASE 5: FINAL REPORT")
    print(f"  Did the system stay available after killing node {TARGET_NODE_FOR_CHAOS}?")
    if read_successful:
        print("  --> \033[1;32mYes\033[0m")
    else:
        print("  --> \033[1;31mNo\033[0m")


if __name__ == "__main__":
    run_chaos_demo()

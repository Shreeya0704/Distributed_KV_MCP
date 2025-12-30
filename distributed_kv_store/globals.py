import os
import httpx
from fastapi import FastAPI

from storage import KeyValueStore
from hashing import ConsistentHashRing
from hinting import HintManager

# --- Configuration ---
NODE_ID = os.getenv("NODE_ID", "node-1")
raw_nodes = os.getenv("CLUSTER_NODES", f"{NODE_ID}")
CLUSTER_NODES = raw_nodes.split(',')

REPLICATION_FACTOR_N = int(os.getenv("REPLICATION_FACTOR_N", "3"))
WRITE_QUORUM_W = int(os.getenv("WRITE_QUORUM_W", "2"))
READ_QUORUM_R = int(os.getenv("READ_QUORUM_R", "2"))

# --- Initialization ---
app = FastAPI(title=f"KV Store Node: {NODE_ID}")

kv_store = KeyValueStore(node_id=NODE_ID)
hash_ring = ConsistentHashRing(nodes=CLUSTER_NODES)
hint_manager = HintManager(node_id=NODE_ID)
http_client = httpx.AsyncClient()

def get_node_url(node_id: str) -> str:
    return f"http://{node_id}:8000"

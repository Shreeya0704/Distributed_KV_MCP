import asyncio
from fastapi import Request, Response, BackgroundTasks, HTTPException

from globals import app, hint_manager, http_client, get_node_url, kv_store, NODE_ID
from coordinator import coordinator_set, coordinator_get
from gossip import GossipManager

# --- Initialization ---
gossip_manager = GossipManager()

# --- Background Tasks ---
async def deliver_hints():
    """Periodically try to deliver stored hints to their target nodes."""
    while True:
        await asyncio.sleep(15) # Check for hints every 15 seconds
        hinted_nodes = hint_manager.get_all_hinted_nodes()
        for target_node in hinted_nodes:
            try:
                # Check if the target node is back online
                health_url = get_node_url(target_node)
                response = await http_client.get(f"{health_url}/health", timeout=2.0)
                if response.status_code == 200:
                    hints = hint_manager.get_hints_for_node(target_node)
                    print(f"Node {target_node} is back online. Delivering {len(hints)} hints.")
                    for key, value_with_vc in hints:
                        # Deliver the hint
                        await http_client.put(f"{health_url}/storage/{key}", json=value_with_vc, timeout=3.0)
                    hint_manager.clear_hints_for_node(target_node)
            except Exception:
                print(f"Hint delivery: Node {target_node} is still offline.")

@app.on_event("startup")
async def on_startup():
    # Start the background tasks
    asyncio.create_task(deliver_hints())
    asyncio.create_task(gossip_manager.gossip())

# --- API Endpoints ---

@app.put("/kv/{key}")
async def set_key(key: str, request: Request):
    return await coordinator_set(key, request, gossip_manager)

@app.get("/kv/{key}")
async def get_key(key: str, background_tasks: BackgroundTasks):
    return await coordinator_get(key, background_tasks, gossip_manager)

# --- Internal & Hinting Endpoints ---

@app.post("/gossip")
async def receive_gossip(request: Request):
    data = await request.json()
    gossip_manager.receive_gossip(data)
    return {"status": "gossip received"}

@app.post("/hints")
async def receive_hint(request: Request):
    data = await request.json()
    hint_manager.add_hint(data['key'], data['value'], data['target_node'])
    return {"status": "hint stored"}

@app.put("/storage/{key}")
async def storage_set(key: str, request: Request):
    data = await request.json()
    kv_store.set(key, data['value'], data['vector_clock'])
    return {"status": "success", "node": NODE_ID}

@app.get("/storage/{key}")
async def storage_get(key: str):
    data = kv_store.get(key)
    if data is None:
        raise HTTPException(status_code=404, detail="Key not found")
    value, vc = data
    return {"value": value, "vector_clock": vc, "node": NODE_ID}

@app.delete("/storage/{key}")
async def storage_delete(key: str):
    if not kv_store.delete(key):
        raise HTTPException(status_code=404, detail="Key not found")
    return Response(status_code=204)

@app.get("/health")
def health_check():
    return {"status": "ok", "node_id": NODE_ID}
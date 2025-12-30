
import asyncio
import httpx
import json
from typing import Dict

# Professional telemetry data
DATA_SET: Dict[str, Dict] = {
    "cluster_node_metadata": {"version": "1.2.0", "env": "production"},
    "replication_policy": {"min_quorum": 3, "strategy": "rack_aware"},
    "auth_service_endpoint": {"url": "http://internal.api/auth", "timeout": 5000},
    "storage_tier_info": {"primary": "nvme", "secondary": "ssd"},
    "maintenance_window": {"start": "02:00UTC", "duration": "1h"}
}

async def seed():
    """Seeds the cluster with professional telemetry data via the coordinator."""
    print("🚀 Seeding cluster with professional telemetry data...")
    async with httpx.AsyncClient() as client:
        for key, value in DATA_SET.items():
            try:
                # We target Node 1 as our entry-point coordinator.
                # The /kv/{key} endpoint is the correct, coordinated entry point.
                response = await client.put(
                    f"http://localhost:8001/kv/{key}", 
                    json={"value": value},  # The coordinator expects a 'value' field
                    timeout=2.0
                )
                response.raise_for_status()
                print(f"✅ Set '{key}': Status {response.status_code}")
            except httpx.HTTPStatusError as e:
                print(f"❌ Failed to seed '{key}': {e.response.text}")
            except Exception as e:
                print(f"❌ An error occurred while seeding '{key}': {e}")

if __name__ == "__main__":
    asyncio.run(seed())

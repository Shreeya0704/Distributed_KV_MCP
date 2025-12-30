import requests
import time
import json
from datetime import datetime, timezone

# This script should be run while the Docker cluster is active.
# It targets node-1 by default as the coordinator entry point.
COORDINATOR_URL = "http://localhost:8001/kv" 

def print_header(title):
    """Prints a formatted header to the console."""
    print("\n" + "="*60)
    print(f"// {title}")
    print("="*60)

def seed_system_health_data():
    """Writes generic system health metrics to the cluster."""
    
    print_header("Seeding Cluster with System Health Data")

    # A dictionary of generic system health keys and values
    health_data = {
        "system.status": {"value": "OK"},
        "telemetry.last_updated": {"value": datetime.now(timezone.utc).isoformat()},
        "cluster.id": {"value": "cluster-us-east-1a"},
        "cluster.load_avg_1m": {"value": "0.65"},
        "cluster.load_avg_5m": {"value": "0.45"},
        "telemetry.active_connections": {"value": 18},
        "system.namespace": {"value": "production"},
    }

    for key, value_obj in health_data.items():
        # The data_write tool in mcp_server.py expects a JSON-serializable value.
        # We wrap the value in a simple object.
        payload = {"value": value_obj}
        
        try:
            # We use the /kv/{key} endpoint, which is handled by the coordinator.
            response = requests.put(f"{COORDINATOR_URL}/{key}", json=payload)
            response.raise_for_status() # Raise an exception for HTTP errors (4xx or 5xx)
            print(f"✅ SUCCESS: Wrote '{key}' = {value_obj}")
        except requests.exceptions.RequestException as e:
            print(f"❌ ERROR: Failed to write '{key}'. Is the cluster running? Details: {e}")
            # If one write fails, it might indicate a bigger problem, so we stop.
            break 
        
        # A small delay to simulate real traffic
        time.sleep(0.2)

    print("\nSeeding complete.")

if __name__ == "__main__":
    seed_system_health_data()
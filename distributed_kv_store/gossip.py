import asyncio
import random
from typing import Dict, List, Any

from globals import CLUSTER_NODES, NODE_ID, http_client, get_node_url

class NodeState:
    def __init__(self, node_id: str, status: str = 'alive', version: int = 0):
        self.node_id = node_id
        self.status = status
        self.version = version

    def to_dict(self) -> Dict[str, Any]:
        return {
            'node_id': self.node_id,
            'status': self.status,
            'version': self.version
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'NodeState':
        return NodeState(data['node_id'], data['status'], data['version'])

class GossipManager:
    def __init__(self):
        self.node_states: Dict[str, NodeState] = {
            node_id: NodeState(node_id) for node_id in CLUSTER_NODES
        }
        self.node_states[NODE_ID].version = 1

    def get_random_peers(self, count: int) -> List[str]:
        peers = [node for node in CLUSTER_NODES if node != NODE_ID]
        return random.sample(peers, min(count, len(peers)))

    async def gossip(self):
        """The main gossip background task."""
        while True:
            await asyncio.sleep(5) # Gossip every 5 seconds
            peers_to_gossip_with = self.get_random_peers(3)
            
            for peer in peers_to_gossip_with:
                try:
                    peer_url = get_node_url(peer)
                    await http_client.post(f"{peer_url}/gossip", json=self.get_node_states_as_dict(), timeout=2.0)
                except Exception as e:
                    print(f"[GOSSIP] Failed to gossip with {peer}: {e}")
                    self.update_node_status(peer, 'suspected')

    def receive_gossip(self, incoming_states: Dict[str, Dict[str, Any]]):
        """Merge incoming gossip with local node states."""
        for node_id, state_data in incoming_states.items():
            incoming_state = NodeState.from_dict(state_data)
            local_state = self.node_states.get(node_id)

            if not local_state or incoming_state.version > local_state.version:
                self.node_states[node_id] = incoming_state

    def update_node_status(self, node_id: str, status: str):
        if node_id in self.node_states:
            self.node_states[node_id].status = status
            self.node_states[node_id].version += 1

    def get_node_states_as_dict(self) -> Dict[str, Dict[str, Any]]:
        return {node_id: state.to_dict() for node_id, state in self.node_states.items()}

    def get_alive_nodes(self) -> List[str]:
        return [node_id for node_id, state in self.node_states.items() if state.status == 'alive']

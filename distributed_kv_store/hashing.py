
import hashlib
import bisect
from typing import List, Dict

class ConsistentHashRing:
    """
    Implements a consistent hash ring with virtual nodes to map keys to nodes.
    """
    def __init__(self, nodes: List[str] = None, vnodes_per_node: int = 128):
        """
        Initializes the consistent hash ring.

        Args:
            nodes: A list of node identifiers.
            vnodes_per_node: The number of virtual nodes to create for each physical node.
        """
        self._vnodes_per_node = vnodes_per_node
        self._ring: Dict[int, str] = {}
        self._sorted_keys: List[int] = []

        if nodes:
            for node in nodes:
                self.add_node(node)

    def _hash(self, key: str) -> int:
        """Hashes a string key to an integer."""
        return int(hashlib.md5(key.encode('utf-8')).hexdigest(), 16)

    def add_node(self, node: str):
        """
        Adds a physical node to the ring, creating its virtual nodes.
        """
        for i in range(self._vnodes_per_node):
            vnode_key = f"{node}:{i}"
            h = self._hash(vnode_key)
            if h in self._ring:
                # Hash collision, should be rare with MD5.
                # In a production system, might need a strategy to handle this.
                continue
            self._ring[h] = node
            bisect.insort(self._sorted_keys, h)

    def remove_node(self, node: str):
        """
        Removes a physical node and all its virtual nodes from the ring.
        """
        for i in range(self._vnodes_per_node):
            vnode_key = f"{node}:{i}"
            h = self._hash(vnode_key)
            if h in self._ring:
                del self._ring[h]
                # This is slow (O(n)), but node removal is infrequent.
                self._sorted_keys.remove(h)

    def get_node_for_key(self, key: str) -> str | None:
        """
        Finds the primary physical node responsible for a given key.

        Args:
            key: The key to map to a node.

        Returns:
            The identifier of the responsible node, or None if the ring is empty.
        """
        if not self._ring:
            return None

        h = self._hash(key)
        # Find the first vnode hash to the right (clockwise) of the key's hash.
        idx = bisect.bisect_right(self._sorted_keys, h)
        # If we wrap around the ring
        if idx == len(self._sorted_keys):
            idx = 0
        
        vnode_hash = self._sorted_keys[idx]
        return self._ring[vnode_hash]

    def get_preference_list(self, key: str, N: int) -> List[str]:
        """
        Finds the N unique physical nodes responsible for a given key.
        This is the "preference list".

        Args:
            key: The key to map to a preference list.
            N: The desired number of unique nodes (replication factor).

        Returns:
            A list of node identifiers.
        """
        if not self._ring:
            return []

        h = self._hash(key)
        idx = bisect.bisect_right(self._sorted_keys, h)
        
        preference_list = []
        seen_nodes = set()
        
        # Get the total number of unique physical nodes
        total_unique_nodes = len(set(self._ring.values()))
        
        # Walk the ring clockwise to find N unique physical nodes
        while len(preference_list) < N and len(preference_list) < total_unique_nodes:
            # Wrap around if we reach the end of the sorted keys list
            if idx == len(self._sorted_keys):
                idx = 0
            
            vnode_hash = self._sorted_keys[idx]
            node = self._ring[vnode_hash]
            
            if node not in seen_nodes:
                preference_list.append(node)
                seen_nodes.add(node)
            
            idx += 1
            
        return preference_list

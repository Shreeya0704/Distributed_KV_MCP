
import os
import shelve
from typing import Dict, Any, Tuple

# Data format for a hint: (key, value, original_target_node)
Hint = Tuple[str, Any, str]

class HintManager:
    """
    Manages the storage of hints for nodes that are temporarily down.
    Hints are stored on disk using the shelve module.
    """
    def __init__(self, node_id: str, storage_path: str = "./data"):
        self.node_id = node_id
        self.storage_path = os.path.join(storage_path, self.node_id)
        os.makedirs(self.storage_path, exist_ok=True)
        # Each key in the shelf is a target_node_id, and the value is a list of hints.
        self._db = shelve.open(os.path.join(self.storage_path, "hints.db"), writeback=True)

    def add_hint(self, key: str, value: Any, target_node: str):
        """Adds a hint to be delivered later."""
        hint = (key, value)
        if target_node not in self._db:
            self._db[target_node] = []
        self._db[target_node].append(hint)
        self._db.sync()

    def get_hints_for_node(self, target_node: str) -> list:
        """Retrieves all hints for a specific target node."""
        return self._db.get(target_node, [])

    def clear_hints_for_node(self, target_node: str):
        """Clears all hints for a specific target node after successful delivery."""
        if target_node in self._db:
            del self._db[target_node]
            self._db.sync()

    def get_all_hinted_nodes(self) -> list:
        """Returns a list of all nodes for which we have stored hints."""
        return list(self._db.keys())

    def close(self):
        self._db.close()

    def __del__(self):
        self.close()

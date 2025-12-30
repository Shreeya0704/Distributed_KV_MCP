
import shelve
import os
from typing import Any, Optional

class KeyValueStore:
    """
    A persistent key-value store using the shelve module.
    """
    def __init__(self, node_id: str, storage_path: str = "./data"):
        """
        Initializes the KeyValueStore.

        Args:
            node_id: A unique identifier for this node.
            storage_path: The directory to store the database files.
        """
        self.node_id = node_id
        self.storage_path = os.path.join(storage_path, self.node_id)
        os.makedirs(self.storage_path, exist_ok=True)
        self._db = shelve.open(os.path.join(self.storage_path, "data.db"), writeback=True)

    def get(self, key: str) -> Optional[tuple[Any, dict]]:
        """
        Retrieves the value and its vector clock for a given key.

        Args:
            key: The key to retrieve.

        Returns:
            A tuple of (value, vector_clock), or None if not found.
        """
        stored_obj = self._db.get(key)
        if stored_obj:
            return stored_obj.get('value'), stored_obj.get('vector_clock')
        return None

    def set(self, key: str, value: Any, vector_clock: dict):
        """
        Stores a key-value pair along with its vector clock.

        Args:
            key: The key to set.
            value: The value to associate with the key.
            vector_clock: The vector clock for this version of the value.
        """
        self._db[key] = {'value': value, 'vector_clock': vector_clock}
        self._db.sync() # Ensure data is written to disk

    def delete(self, key: str) -> bool:
        """
        Deletes a key-value pair.

        Args:
            key: The key to delete.

        Returns:
            True if the key was found and deleted, False otherwise.
        """
        if key in self._db:
            del self._db[key]
            self._db.sync()
            return True
        return False

    def close(self):
        """
        Closes the database connection.
        """
        self._db.close()

    def __del__(self):
        """
        Ensures the database is closed when the object is destroyed.
        """
        self.close()

if __name__ == "__main__":
    # Example Usage
    print("Initializing KeyValueStore for node 'node-1'...")
    # Create a store for a node named 'node-1'
    store = KeyValueStore(node_id="node-1")

    # Set some values
    print("Setting key 'name' to 'gemini'")
    store.set("name", "gemini")
    print("Setting key 'version' to '1.0'")
    store.set("version", "1.0")

    # Get and print values
    name = store.get("name")
    version = store.get("version")
    print(f"Retrieved name: {name}")
    print(f"Retrieved version: {version}")

    # Delete a value
    print("Deleting key 'version'...")
    deleted = store.delete("version")
    print(f"Deletion status for 'version': {deleted}")

    # Try to get the deleted value
    deleted_version = store.get("version")
    print(f"Retrieved version after deletion: {deleted_version}")

    # Close the store
    store.close()
    print("Store closed.")

    # Verify persistence by creating a new instance
    print("\nRe-initializing store to verify persistence...")
    store2 = KeyValueStore(node_id="node-1")
    persisted_name = store2.get("name")
    print(f"Retrieved 'name' from new instance: {persisted_name}")
    store2.close()

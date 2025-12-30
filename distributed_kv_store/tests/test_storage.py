
import unittest
import os
import shutil

from storage import KeyValueStore

class TestKeyValueStore(unittest.TestCase):

    def setUp(self):
        self.storage_path = './test_data'
        os.makedirs(self.storage_path, exist_ok=True)
        self.store = KeyValueStore(node_id='test_node', storage_path=self.storage_path)

    def tearDown(self):
        self.store.close()
        shutil.rmtree(self.storage_path)

    def test_set_and_get(self):
        self.store.set('my_key', 'my_value', {'node1': 1})
        value, vc = self.store.get('my_key')
        self.assertEqual(value, 'my_value')
        self.assertEqual(vc, {'node1': 1})

    def test_get_nonexistent_key(self):
        self.assertIsNone(self.store.get('nonexistent_key'))

    def test_delete(self):
        self.store.set('key_to_delete', 'some_value', {'node1': 1})
        self.assertTrue(self.store.delete('key_to_delete'))
        self.assertIsNone(self.store.get('key_to_delete'))
        self.assertFalse(self.store.delete('key_to_delete'))

    def test_persistence(self):
        self.store.set('persistent_key', 'persistent_value', {'node1': 1})
        self.store.close()
        
        # Re-open the store
        new_store = KeyValueStore(node_id='test_node', storage_path=self.storage_path)
        value, vc = new_store.get('persistent_key')
        self.assertEqual(value, 'persistent_value')
        self.assertEqual(vc, {'node1': 1})
        new_store.close()

if __name__ == '__main__':
    unittest.main()

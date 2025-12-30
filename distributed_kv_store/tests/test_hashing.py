
import unittest
from collections import Counter

from hashing import ConsistentHashRing

class TestConsistentHashRing(unittest.TestCase):

    def test_add_and_remove_node(self):
        ring = ConsistentHashRing(nodes=['node1', 'node2'])
        self.assertIn('node1', ring.get_preference_list('some_key', 3))
        self.assertIn('node2', ring.get_preference_list('some_key', 3))

        ring.remove_node('node1')
        self.assertNotIn('node1', ring.get_preference_list('some_key', 3))
        self.assertIn('node2', ring.get_preference_list('some_key', 3))

    def test_get_node_for_key(self):
        ring = ConsistentHashRing(nodes=['node1', 'node2', 'node3'])
        node = ring.get_node_for_key('my_key')
        self.assertIn(node, ['node1', 'node2', 'node3'])

    def test_get_preference_list(self):
        nodes = [f'node{i}' for i in range(5)]
        ring = ConsistentHashRing(nodes=nodes)
        
        pref_list = ring.get_preference_list('some_other_key', 3)
        self.assertEqual(len(pref_list), 3)
        self.assertEqual(len(set(pref_list)), 3) # Ensure unique nodes
        for node in pref_list:
            self.assertIn(node, nodes)

    def test_distribution(self):
        nodes = [f'node{i}' for i in range(10)]
        ring = ConsistentHashRing(nodes=nodes, vnodes_per_node=256)
        
        num_keys = 10000
        keys = [f'key-{i}' for i in range(num_keys)]
        
        node_assignments = [ring.get_node_for_key(key) for key in keys]
        counts = Counter(node_assignments)
        
        # Check that the distribution is roughly even.
        # Perfect distribution would be num_keys / len(nodes) = 1000
        # We'll allow for some variance.
        expected_avg = num_keys / len(nodes)
        for node in nodes:
            self.assertAlmostEqual(counts[node], expected_avg, delta=expected_avg)

if __name__ == '__main__':
    unittest.main()

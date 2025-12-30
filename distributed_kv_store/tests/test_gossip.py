import unittest
from unittest.mock import patch

from gossip import GossipManager, NodeState

class TestGossipManager(unittest.TestCase):

    def setUp(self):
        with patch('gossip.CLUSTER_NODES', ['node-1', 'node-2', 'node-3', 'node-4', 'node-5']):
            self.gossip_manager = GossipManager()

    def test_initial_node_states(self):
        self.assertEqual(len(self.gossip_manager.node_states), 5) # 5 nodes in CLUSTER_NODES
        self.assertIn('node-1', self.gossip_manager.node_states)
        self.assertEqual(self.gossip_manager.node_states['node-1'].status, 'alive')

    def test_get_random_peers(self):
        with patch('random.sample', return_value=['node-2', 'node-3']):
            peers = self.gossip_manager.get_random_peers(2)
            self.assertEqual(len(peers), 2)
            self.assertNotIn('node-1', peers)

    def test_receive_gossip(self):
        incoming_gossip = {
            'node-2': {'node_id': 'node-2', 'status': 'suspected', 'version': 5}
        }
        self.gossip_manager.receive_gossip(incoming_gossip)
        self.assertEqual(self.gossip_manager.node_states['node-2'].status, 'suspected')
        self.assertEqual(self.gossip_manager.node_states['node-2'].version, 5)

    def test_receive_stale_gossip(self):
        self.gossip_manager.node_states['node-2'].version = 6
        incoming_gossip = {
            'node-2': {'node_id': 'node-2', 'status': 'suspected', 'version': 5}
        }
        self.gossip_manager.receive_gossip(incoming_gossip)
        self.assertEqual(self.gossip_manager.node_states['node-2'].status, 'alive') # Should not change
        self.assertEqual(self.gossip_manager.node_states['node-2'].version, 6)

    def test_update_node_status(self):
        self.gossip_manager.update_node_status('node-3', 'suspected')
        self.assertEqual(self.gossip_manager.node_states['node-3'].status, 'suspected')
        self.assertEqual(self.gossip_manager.node_states['node-3'].version, 1)

if __name__ == '__main__':
    unittest.main()


import unittest

from vector_clock import VectorClockManager

class TestVectorClockManager(unittest.TestCase):

    def test_compare_less_than(self):
        vc1 = {'node1': 1, 'node2': 1}
        vc2 = {'node1': 1, 'node2': 2}
        self.assertEqual(VectorClockManager.compare(vc1, vc2), 'less_than')

    def test_compare_greater_than(self):
        vc1 = {'node1': 2, 'node2': 1}
        vc2 = {'node1': 1, 'node2': 1}
        self.assertEqual(VectorClockManager.compare(vc1, vc2), 'greater_than')

    def test_compare_equal(self):
        vc1 = {'node1': 1, 'node2': 1}
        vc2 = {'node1': 1, 'node2': 1}
        self.assertEqual(VectorClockManager.compare(vc1, vc2), 'equal')

    def test_compare_concurrent(self):
        vc1 = {'node1': 1, 'node2': 2}
        vc2 = {'node1': 2, 'node2': 1}
        self.assertEqual(VectorClockManager.compare(vc1, vc2), 'concurrent')

    def test_increment(self):
        vc = {'node1': 1}
        new_vc = VectorClockManager.increment(vc, 'node2')
        self.assertEqual(new_vc, {'node1': 1, 'node2': 1})
        
        new_vc_2 = VectorClockManager.increment(new_vc, 'node1')
        self.assertEqual(new_vc_2, {'node1': 2, 'node2': 1})

    def test_merge(self):
        clocks = [
            {'node1': 1, 'node2': 2},
            {'node1': 2, 'node3': 1},
            {'node2': 3, 'node4': 1}
        ]
        merged_vc = VectorClockManager.merge(clocks)
        self.assertEqual(merged_vc, {'node1': 2, 'node2': 3, 'node3': 1, 'node4': 1})

if __name__ == '__main__':
    unittest.main()

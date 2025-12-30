
from typing import Dict, List, Tuple

VectorClock = Dict[str, int]

class VectorClockManager:
    @staticmethod
    def compare(vc1: VectorClock, vc2: VectorClock) -> str:
        """
        Compares two vector clocks.
        Returns 'less_than', 'greater_than', 'equal', or 'concurrent'.
        """
        vc1_keys = set(vc1.keys())
        vc2_keys = set(vc2.keys())
        all_keys = vc1_keys.union(vc2_keys)

        vc1_is_less = True
        vc2_is_less = True

        for key in all_keys:
            val1 = vc1.get(key, 0)
            val2 = vc2.get(key, 0)
            if val1 > val2:
                vc1_is_less = False
            if val2 > val1:
                vc2_is_less = False

        if vc1_is_less and vc2_is_less:
            return 'equal'
        elif vc1_is_less:
            return 'less_than'  # vc1 is an ancestor of vc2
        elif vc2_is_less:
            return 'greater_than' # vc2 is an ancestor of vc1
        else:
            return 'concurrent' # Concurrent change

    @staticmethod
    def increment(vc: VectorClock, node_id: str) -> VectorClock:
        """Increments the clock for a given node_id."""
        new_vc = vc.copy()
        new_vc[node_id] = new_vc.get(node_id, 0) + 1
        return new_vc

    @staticmethod
    def merge(clocks: List[VectorClock]) -> VectorClock:
        """Merges multiple vector clocks into one, taking the max of each entry."""
        merged_vc = {}
        for vc in clocks:
            for node_id, counter in vc.items():
                merged_vc[node_id] = max(merged_vc.get(node_id, 0), counter)
        return merged_vc

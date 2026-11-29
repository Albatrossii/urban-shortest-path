import unittest

from src.algorithms import astar, dijkstra
from src.contracts import Arc, Graph


class AlgorithmTests(unittest.TestCase):
    def test_priority_ties_and_equal_cost_predecessors(self):
        # B has a smaller g than A, but A and B have identical g+h.
        graph = Graph(
            {"S": (0, 0), "A": (20, 0), "B": (10, 0), "G": (30, 0)},
            {"S": [Arc("A", "SA", 20, 2), Arc("B", "SB", 10, 1)],
             "A": [Arc("G", "AG", 10, 1)], "B": [Arc("G", "BG", 20, 2)], "G": []},
            36,
        )
        for search, middle in ((dijkstra, "B"), (astar, "A")):
            with self.subTest(algorithm=search.__name__):
                result = search(graph, "S", "G")
                self.assertEqual(result.path, ["S", middle, "G"])
                self.assertEqual(result.road_ids, ["S" + middle, middle + "G"])
                self.assertEqual((result.total_time_s, result.total_distance_m), (3, 30))

    def test_stale_entry_does_not_increment_expanded_nodes(self):
        graph = Graph(
            {"S": (0, 0), "A": (10, 0), "Y": (20, 0), "G": (30, 0)},
            {"S": [Arc("A", "SA", 10, 1), Arc("Y", "SY", 20, 6)],
             "A": [Arc("Y", "AY", 10, 1)], "Y": [Arc("G", "YG", 10, 10)], "G": []},
            36,
        )
        for search in (dijkstra, astar):
            with self.subTest(algorithm=search.__name__):
                result = search(graph, "S", "G")
                self.assertEqual(result.path, ["S", "A", "Y", "G"])
                self.assertEqual(result.total_time_s, 12)
                self.assertEqual(result.expanded_nodes, 4)

    def test_same_node_requires_an_existing_node(self):
        graph = Graph({"S": (0, 0)}, {"S": []}, 36)
        for search in (dijkstra, astar):
            with self.subTest(algorithm=search.__name__):
                result = search(graph, "S", "S")
                self.assertTrue(result.found)
                self.assertEqual((result.path, result.road_ids), (["S"], []))
                self.assertEqual((result.total_time_s, result.total_distance_m), (0, 0))
                self.assertEqual(result.expanded_nodes, 1)
                with self.assertRaises(ValueError):
                    search(graph, "missing", "missing")

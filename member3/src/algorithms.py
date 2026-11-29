"""Time-optimal routes on a validated, scenario-specific road graph."""

from heapq import heappop, heappush
from math import dist, inf

from src.contracts import Arc, Graph, SearchResult


def dijkstra(graph: Graph, start: str, goal: str) -> SearchResult:
    """Find a minimum-time route, prioritizing time from the start."""
    return _shortest_path(graph, start, goal, use_heuristic=False)


def astar(graph: Graph, start: str, goal: str) -> SearchResult:
    """Find a minimum-time route using straight-line travel time as a lower bound."""
    return _shortest_path(graph, start, goal, use_heuristic=True)


def _shortest_path(graph: Graph, start: str, goal: str, *, use_heuristic: bool) -> SearchResult:
    for node in (start, goal):
        if node not in graph.coords:
            raise ValueError(f"Unknown node: {node!r}")

    def priority(node: str, seconds: float) -> float:
        if use_heuristic:
            remaining_m = dist(graph.coords[node], graph.coords[goal])
            return seconds + 3.6 * remaining_m / graph.vmax_kmh
        return seconds

    best_time = {start: 0.0}
    predecessor: dict[str, tuple[str, Arc]] = {}
    closed: set[str] = set()
    # Node ID breaks priority ties; the time snapshot identifies stale entries.
    frontier = [(priority(start, 0.0), start, 0.0)]
    while frontier:
        _, node, seconds = heappop(frontier)
        if seconds != best_time[node] or node in closed:
            continue
        closed.add(node)
        if node == goal:
            return _reconstruct(predecessor, start, goal, seconds, len(closed))

        for arc in graph.adj[node]:
            candidate = seconds + arc.time_s
            if arc.to in closed or candidate >= best_time.get(arc.to, inf):
                continue
            best_time[arc.to] = candidate
            predecessor[arc.to] = (node, arc)
            heappush(frontier, (priority(arc.to, candidate), arc.to, candidate))

    return SearchResult(False, [], [], None, None, len(closed))


def _reconstruct(
    predecessor: dict[str, tuple[str, Arc]],
    start: str,
    goal: str,
    seconds: float,
    expanded_nodes: int,
) -> SearchResult:
    node = goal
    path = [goal]
    road_ids = []
    distance_m = 0.0
    while node != start:
        node, arc = predecessor[node]
        path.append(node)
        road_ids.append(arc.road_id)
        distance_m += arc.length_m
    path.reverse()
    road_ids.reverse()
    return SearchResult(True, path, road_ids, seconds, distance_m, expanded_nodes)

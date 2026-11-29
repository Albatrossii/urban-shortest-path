"""Run from member3 with: python -m examples.city40_search"""

from pathlib import Path

from src.algorithms import astar, dijkstra
from src.data_loader import load_graph


def main() -> None:
    data = Path(__file__).resolve().parents[1] / "data" / "city40"
    graph = load_graph(
        str(data / "nodes.csv"), str(data / "roads.csv"), str(data / "scenarios.json"), "normal"
    )
    for search in (dijkstra, astar):
        result = search(graph, "N00", "N39")
        print(search.__name__, result)


if __name__ == "__main__":
    main()

"""Recheck the member-two deliverable from the repository root.

    python -X utf8 -m pip install -r member3/requirements.txt
    python submissions/luo-yongjun/verify_algorithms.py

Add --output <path-to-json> to save the evidence.
"""

import argparse
import json
import platform
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import networkx as nx

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[2]
MEMBER3 = ROOT / "member3"
DATA = MEMBER3 / "data"
sys.path.insert(0, str(MEMBER3))

from src import team_api
from src.data_checks import check_city_scenarios, sha256
from src.experiments import load_official
from src.validation import boundary_checks, checked_call, close, nx_graph, require


def file_hashes():
    inputs = sorted(DATA.rglob("*.csv")) + sorted(DATA.rglob("*.json"))
    sources = sorted((MEMBER3 / "src").glob("*.py"))
    files = inputs + sources + [SCRIPT, MEMBER3 / "requirements.txt"]
    return {path.relative_to(ROOT).as_posix(): sha256(path) for path in files}


def check_baseline(baseline, city_times):
    folder = DATA / "city40"
    basis = json.loads((folder / "scenario_basis.json").read_text(encoding="utf-8"))
    scenarios = json.loads((folder / "scenarios.json").read_text(encoding="utf-8"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    require((basis["graph_id"], basis["scenario_id"], basis["start"], basis["goal"]) ==
            ("city40", "normal", "N00", "N39"), "Unexpected baseline query")
    hashes = {name: sha256(folder / name) for name in ("nodes.csv", "roads.csv")}
    require(basis["source_sha256"] == hashes, "Baseline input hashes differ")
    saved = basis["baseline"]
    for field in ("path", "road_ids", "expanded_nodes"):
        require(getattr(baseline, field) == saved[field], f"Baseline differs on {field}")
    for field in ("total_time_s", "total_distance_m"):
        require(close(getattr(baseline, field), saved[field]), f"Baseline differs on {field}")

    check_city_scenarios(scenarios, baseline)
    selection = basis["scenario_selection"]
    factors = scenarios["congested"]["speed_factors"]
    affected = [road for road in baseline.road_ids if road in factors]
    require(selection["congested_road_ids"] == affected, "Unexpected congestion road list")
    require(all(close(factor, selection["speed_factor"]) for factor in factors.values()),
            "Unexpected congestion speed factor")
    require(scenarios["closed"]["closed_roads"] == [selection["closed_road_id"]],
            "Unexpected closure road")
    require(selection["closed_graph_reachable"] is True and "closed" in city_times,
            "Closed-road route must remain reachable")
    generation = manifest["scenario_generation"]
    require(generation["baseline_query"] == "N00->N39" and
            generation["baseline_road_ids"] == baseline.road_ids and
            generation["congested_road_ids"] == affected and
            generation["closed_road_id"] == selection["closed_road_id"],
            "Manifest differs from verified scenario selection")
    require(all(t >= baseline.total_time_s - 1e-6 for t in city_times.values()),
            "Slowing or closing a road reduced the shortest time")
    return {"status": "matched", "graph_id": "city40", "start": "N00", "goal": "N39",
            "official_normal_dijkstra": asdict(baseline), "scenario_selection": selection,
            "scenario_time_s": city_times,
            "checked_files": ["scenario_basis.json", "scenarios.json", "manifest.json"]}


def verify():
    hashes = file_hashes()
    boundaries = boundary_checks(team_api)
    records = []
    city_times = {}
    baseline = None
    for query in load_official(team_api, DATA, "all"):
        graph = query["graph"]
        start, goal = query["start"], query["goal"]
        reference = nx.shortest_path_length(nx_graph(graph), start, goal, weight="weight")
        record = {key: value for key, value in query.items() if key != "graph"}
        record["networkx_time_s"] = reference
        record["algorithms"] = {}
        for algorithm in (team_api.dijkstra, team_api.astar):
            result = checked_call(algorithm, graph, start, goal)
            require(result.found and close(result.total_time_s, reference),
                    f"{query['graph_id']}/{query['query_id']}/{algorithm.__name__}: reference mismatch")
            record["algorithms"][algorithm.__name__] = asdict(result)
            if query["graph_id"] == "city40" and algorithm is team_api.dijkstra:
                city_times[query["scenario_id"]] = result.total_time_s
                if query["scenario_id"] == "normal":
                    baseline = result
        records.append(record)

    require(len(boundaries) == 14 and len(records) == 43, "Unexpected case count")
    require(baseline is not None, "Missing city40 normal baseline")
    comparison = check_baseline(baseline, city_times)
    require(hashes == file_hashes(), "An input or source changed during verification")
    return {
        "status": "passed", "scope": "Member 2 algorithm correctness and baseline handoff",
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "networkx": nx.__version__},
        "reproduce_from_repo_root": "python submissions/luo-yongjun/verify_algorithms.py",
        "comparison": {"reference": "NetworkX shortest_path_length on directed arcs weighted by time_s",
                       "rel_tol": 1e-9, "abs_tol": 1e-6,
                       "per_result_checks": ["reachability and optimal time",
                           "start, goal, road IDs, continuity and absence of closed roads",
                           "sum of edge travel times and lengths against returned totals",
                           "input graph unchanged and expanded node count in bounds"]},
        "boundary_check_count": len(boundaries), "query_count": len(records),
        "algorithm_result_count": sum(len(row["algorithms"]) for row in records),
        "boundary_checks": boundaries, "city40_baseline_comparison": comparison,
        "queries": records, "file_sha256": hashes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="Save the validated report to a JSON file.")
    args = parser.parse_args()
    if args.output and (args.output.suffix.lower() != ".json" or args.output.resolve().is_relative_to(DATA)):
        parser.error("Choose a .json report path outside the input data directory.")
    report = verify()
    if args.output:
        payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_bytes(payload.encode("utf-8"))
            temporary.replace(args.output)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Passed {report['boundary_check_count']} boundary checks and "
          f"{report['algorithm_result_count']} algorithm results across {report['query_count']} queries.")
    print("City40 baseline route, costs, expansion count and scenario selection match.")


if __name__ == "__main__":
    main()

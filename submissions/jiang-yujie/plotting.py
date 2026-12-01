"""从正式结果目录生成图表。在 member3 下运行 python -X utf8 -m src.plotting。

图片只做展示，不改动任何结果文件。数值全部读自已冻结的 run 目录，脚本内会重新核验
路线距离与预计通行时间，核验不通过则不出图。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FIGURES = ROOT / "figures"

# 论文正文栏宽 16 cm，全部图按同一宽度出图，保证各图字号一致。
WIDTH_IN = 6.30
DPI_PNG = 300
CN_FONTS = ("Microsoft YaHei", "SimHei")
SCENARIO_LABELS = {"normal": "正常", "congested": "局部拥堵", "closed": "道路封闭"}
SCENARIO_ORDER = ("normal", "congested", "closed")
ALGO_LABELS = {"dijkstra": "Dijkstra", "astar": "A*"}
ALGO_ORDER = ("dijkstra", "astar")
ALGO_COLORS = {"dijkstra": "#1f4e9c", "astar": "#c0392b"}
ALGO_MARKERS = {"dijkstra": "o", "astar": "s"}

COLOR_ROAD = "#c8cdd4"
COLOR_NODE = "#5a6472"
COLOR_ROUTE = "#1a56c4"
COLOR_START = "#1e8449"
COLOR_GOAL = "#a93226"
COLOR_CONCESTED = "#e67e22"
COLOR_CLOSED = "#c0392b"

SIM_NOTE = "静态模拟路网数据，非真实城市实测出行时间"


def pick_font():
    """选一个可用的中文字体；找不到就报错，不让图静默变成方框。"""
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in CN_FONTS:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["axes.unicode_minus"] = False
            return name
    raise SystemExit(
        "未找到可用的中文字体（尝试过：" + "、".join(CN_FONTS) + "）。"
        "请安装 Microsoft YaHei 或 SimHei 后重试，否则图内中文会变成方框。"
    )


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def resolve_run_dir(explicit):
    if explicit:
        run_dir = Path(explicit).resolve()
        if not run_dir.is_dir():
            raise SystemExit(f"结果目录不存在：{run_dir}")
        return run_dir
    candidates = sorted(p for p in (ROOT / "results").glob("run_*") if p.is_dir())
    if not candidates:
        raise SystemExit(f"在 {ROOT / 'results'} 下没有找到 run_* 结果目录。")
    return candidates[-1]


def load_network():
    coords = {
        row["node_id"]: (float(row["x_m"]), float(row["y_m"]))
        for row in read_csv(DATA / "city40" / "nodes.csv")
    }
    roads = {
        row["road_id"]: {
            "u": row["u"],
            "v": row["v"],
            "length_m": float(row["length_m"]),
            "speed_kmh": float(row["speed_kmh"]),
        }
        for row in read_csv(DATA / "city40" / "roads.csv")
    }
    scenarios = json.loads((DATA / "city40" / "scenarios.json").read_text(encoding="utf-8-sig"))
    return coords, roads, scenarios


def collect(run_dir, coords, roads, scenarios):
    """读取结果并核验；返回绘图要用的全部数据结构。"""
    query_rows = read_csv(run_dir / "query_results.csv")
    scenario_summary = read_csv(run_dir / "scenario_summary.csv")
    scale_summary = read_csv(run_dir / "scale_summary.csv")
    speedup_summary = read_csv(run_dir / "speedup_summary.csv")

    city = [r for r in query_rows if r["graph_id"] == "city40"]
    if not city:
        raise SystemExit(f"{run_dir} 的 query_results.csv 中没有 city40 记录。")

    routes = {}
    for row in city:
        scenario_id = row["scenario_id"]
        path = json.loads(row["path_json"])
        road_ids = json.loads(row["road_ids_json"])
        key = (scenario_id, row["algorithm"])
        routes[key] = {
            "path": path,
            "road_ids": road_ids,
            "total_distance_m": float(row["total_distance_m"]),
            "total_time_s": float(row["total_time_s"]),
            "expanded_nodes": int(row["expanded_nodes"]),
        }
        check_route(scenario_id, row["algorithm"], routes[key], coords, roads, scenarios)

    # 两算法路线相同时只允许画一条线，这里先用数据确认前提成立。
    for scenario_id in SCENARIO_ORDER:
        d = routes[(scenario_id, "dijkstra")]["path"]
        a = routes[(scenario_id, "astar")]["path"]
        if d != a:
            raise SystemExit(
                f"{scenario_id} 情景下两算法路线不同，图 2 需分别绘制；"
                "请先更新本脚本的绘图逻辑再出图。"
            )

    scales = sorted({int(r["node_count"]) for r in scale_summary})
    graph_ids = {int(r["node_count"]): r["graph_id"] for r in scale_summary}
    series = defaultdict(dict)
    for row in scale_summary:
        series[row["algorithm"]][int(row["node_count"])] = {
            "median_query_ms": float(row["median_query_ms"]),
            "median_expanded_nodes": float(row["median_expanded_nodes"]),
        }
    check_scale(series, scales)

    per_query_expanded = defaultdict(list)
    nodes_of_graph = {r["graph_id"]: int(r["node_count"]) for r in scale_summary}
    for row in query_rows:
        if row["experiment_id"] != "scale":
            continue
        per_query_expanded[(row["algorithm"], nodes_of_graph[row["graph_id"]])].append(
            int(row["expanded_nodes"])
        )

    speedup = {int(r["node_count"]): float(r["median_paired_speedup"]) for r in speedup_summary}

    return {
        "routes": routes,
        "scenario_summary": scenario_summary,
        "series": series,
        "scales": scales,
        "graph_ids": graph_ids,
        "per_query_expanded": per_query_expanded,
        "speedup": speedup,
        "city_rows": city,
    }


def check_route(scenario_id, algorithm, route, coords, roads, scenarios):
    """路线、距离、时间必须与 roads.csv 和 scenarios.json 自洽。"""
    label = f"{scenario_id}/{algorithm}"
    path, road_ids = route["path"], route["road_ids"]
    if len(road_ids) != len(path) - 1:
        raise SystemExit(f"{label}：道路数 {len(road_ids)} 与节点数 {len(path)} 不匹配。")

    scenario = scenarios[scenario_id]
    speed_factors = scenario["speed_factors"]
    closed = set(scenario["closed_roads"])

    total_length = 0.0
    total_time = 0.0
    for index, road_id in enumerate(road_ids):
        road = roads[road_id]
        if road_id in closed:
            raise SystemExit(f"{label}：路线经过了封闭道路 {road_id}。")
        if {road["u"], road["v"]} != {path[index], path[index + 1]}:
            raise SystemExit(
                f"{label}：第 {index + 1} 段道路 {road_id} 连接 {road['u']}–{road['v']}，"
                f"与路径 {path[index]}–{path[index + 1]} 不符。"
            )
        total_length += road["length_m"]
        total_time += 3.6 * road["length_m"] / (road["speed_kmh"] * speed_factors.get(road_id, 1.0))

    if not math.isclose(total_length, route["total_distance_m"], abs_tol=1e-6):
        raise SystemExit(
            f"{label}：路线距离 {route['total_distance_m']} m 与逐段求和 {total_length} m 不符。"
        )
    if not math.isclose(total_time, route["total_time_s"], abs_tol=1e-6):
        raise SystemExit(
            f"{label}：预计通行时间 {route['total_time_s']} s 与按情景重算的 {total_time} s 不符。"
        )

    for node_id in path:
        if node_id not in coords:
            raise SystemExit(f"{label}：路径节点 {node_id} 不在 nodes.csv 中。")


def check_scale(series, scales):
    """规模序列必须单调，且每档 A* 的耗时与扩展节点数都不高于 Dijkstra。"""
    for algorithm in ALGO_ORDER:
        values = series[algorithm]
        if sorted(values) != scales:
            raise SystemExit(f"{algorithm} 的规模档位与其他算法不一致。")
        times = [values[n]["median_query_ms"] for n in scales]
        if any(b <= a for a, b in zip(times, times[1:])):
            raise SystemExit(f"{algorithm} 的耗时没有随规模单调上升，数据可能拼接错误。")
    for n in scales:
        if series["astar"][n]["median_query_ms"] >= series["dijkstra"][n]["median_query_ms"]:
            raise SystemExit(f"{n} 节点：A* 耗时未低于 Dijkstra，与理论不符。")
        if series["astar"][n]["median_expanded_nodes"] >= series["dijkstra"][n]["median_expanded_nodes"]:
            raise SystemExit(f"{n} 节点：A* 扩展节点数未低于 Dijkstra，与理论不符。")


def road_segment(road, coords):
    return [coords[road["u"]][0], coords[road["v"]][0]], [coords[road["u"]][1], coords[road["v"]][1]]


def style_axes(ax):
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#dfe3e8")


def draw_base_network(ax, coords, roads, labels=True):
    for road in roads.values():
        xs, ys = road_segment(road, coords)
        ax.plot(xs, ys, color=COLOR_ROAD, linewidth=1.0, zorder=1, solid_capstyle="round")
    xs = [p[0] for p in coords.values()]
    ys = [p[1] for p in coords.values()]
    ax.scatter(xs, ys, s=14, color="white", edgecolors=COLOR_NODE, linewidths=0.8, zorder=3)
    if labels:
        for node_id, (x, y) in coords.items():
            ax.annotate(
                node_id,
                (x, y),
                textcoords="offset points",
                xytext=(3, 3),
                fontsize=6,
                color=COLOR_NODE,
                zorder=4,
            )


def mark_endpoints(ax, coords, start, goal):
    # 起终点标签放在外侧下方，避开相邻节点编号。
    for node_id, color, label, dx, dy, ha in (
        (start, COLOR_START, "起点", -6, -16, "center"),
        (goal, COLOR_GOAL, "终点", 6, -16, "center"),
    ):
        x, y = coords[node_id]
        ax.scatter([x], [y], s=110, color=color, edgecolors="white", linewidths=1.2, zorder=6)
        ax.annotate(
            f"{node_id} {label}",
            (x, y),
            textcoords="offset points",
            xytext=(dx, dy),
            ha=ha,
            fontsize=8,
            color=color,
            fontweight="bold",
            zorder=7,
        )


def draw_route(ax, route, coords):
    xs = [coords[n][0] for n in route["path"]]
    ys = [coords[n][1] for n in route["path"]]
    ax.plot(xs, ys, color=COLOR_ROUTE, linewidth=2.6, zorder=5, solid_capstyle="round",
            solid_joinstyle="round")


def figure1(coords, roads, start, goal):
    """图 1 基础路网与起终点。"""
    fig, ax = plt.subplots(figsize=(WIDTH_IN, WIDTH_IN * 0.62))
    draw_base_network(ax, coords, roads)
    mark_endpoints(ax, coords, start, goal)
    style_axes(ax)

    min_x = min(p[0] for p in coords.values())
    max_x = max(p[0] for p in coords.values())
    min_y = min(p[1] for p in coords.values())
    max_y = max(p[1] for p in coords.values())
    ax.set_xlim(min_x - 150, max_x + 150)
    ax.set_ylim(min_y - 220, max_y + 120)

    # 200 m 比例尺，放在右下角空白处，避开起终点标签。
    scale_len = 200
    x0 = max_x - scale_len - 30
    y0 = min_y - 130
    ax.plot([x0, x0 + scale_len], [y0, y0], color="#333333", linewidth=1.6, zorder=5)
    ax.text(x0 + scale_len / 2, y0 - 30, "200 m", ha="center", va="top", fontsize=7, color="#333333")

    ax.set_title(
        f"图 1  基础路网与起终点（{len(coords)} 个路口、{len(roads)} 条双向道路）",
        fontsize=10,
        pad=8,
    )
    ax.text(0.5, -0.02, "坐标单位为米，采用本地平面直角坐标；" + SIM_NOTE,
            transform=ax.transAxes, ha="center", va="top", fontsize=7, color="#5a6472")
    return fig


def figure2(record, coords, roads, scenarios, start, goal):
    """图 2 三情景路线对比，三格道路布局与坐标完全一致。"""
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH_IN, WIDTH_IN * 0.44))
    routes = record["routes"]
    min_x = min(p[0] for p in coords.values())
    max_x = max(p[0] for p in coords.values())
    min_y = min(p[1] for p in coords.values())
    max_y = max(p[1] for p in coords.values())
    trunk = set.intersection(*(set(routes[(s, "dijkstra")]["road_ids"]) for s in SCENARIO_ORDER))

    for ax, scenario_id in zip(axes, SCENARIO_ORDER):
        draw_base_network(ax, coords, roads, labels=False)

        scenario = scenarios[scenario_id]
        for road_id in scenario["speed_factors"]:
            xs, ys = road_segment(roads[road_id], coords)
            ax.plot(xs, ys, color=COLOR_CONCESTED, linewidth=4.5, alpha=0.75, zorder=2,
                    solid_capstyle="round")
        for road_id in scenario["closed_roads"]:
            xs, ys = road_segment(roads[road_id], coords)
            ax.plot(xs, ys, color=COLOR_CLOSED, linewidth=5.0, zorder=2, solid_capstyle="round")
            ax.scatter([sum(xs) / 2], [sum(ys) / 2], marker="x", s=80, color="white",
                       linewidths=2.2, zorder=3)

        route = routes[(scenario_id, "dijkstra")]
        draw_route(ax, route, coords)

        style_axes(ax)
        ax.set_xlim(min_x - 40, max_x + 40)
        ax.set_ylim(min_y - 40, max_y + 120)
        ax.set_title(
            f"{SCENARIO_LABELS[scenario_id]}　{route['total_time_s']:.1f} s · "
            f"{route['total_distance_m']:.0f} m",
            fontsize=9,
            pad=6,
        )

        # 小图只有 5 cm 宽，逐个标注 12 个节点会糊成一团，改为标出该情景的分歧道路。
        diverged = [r for r in route["road_ids"] if r not in trunk]
        if diverged:
            note = "分歧道路：" + " ".join(diverged)
        else:
            note = "基准路线"
        ax.text(0.5, -0.03, note, transform=ax.transAxes, ha="center", va="top",
                fontsize=7, color="#2c3e50")

    for ax in axes:
        for node_id, color, short in ((start, COLOR_START, "起"), (goal, COLOR_GOAL, "终")):
            x, y = coords[node_id]
            ax.scatter([x], [y], s=70, color=color, edgecolors="white", linewidths=1.2, zorder=6)
            ax.annotate(f"{node_id}{short}", (x, y), textcoords="offset points",
                        xytext=(0, 9), ha="center", fontsize=7.5, color=color,
                        fontweight="bold", zorder=7)

    handles = [
        Line2D([], [], color=COLOR_ROUTE, linewidth=2.6, label="最短预计通行时间路线"),
        Line2D([], [], color=COLOR_CONCESTED, linewidth=4.5, alpha=0.75, label="降速道路（0.3 倍）"),
        Line2D([], [], color=COLOR_CLOSED, linewidth=5.0, label="封闭道路"),
        Line2D([], [], color=COLOR_START, marker="o", linestyle="none", markersize=7, label="起点 N00"),
        Line2D([], [], color=COLOR_GOAL, marker="o", linestyle="none", markersize=7, label="终点 N39"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=7, frameon=False,
               bbox_to_anchor=(0.5, 0.035))
    fig.suptitle("图 2  三种交通情景下的最短预计通行时间路线对比", fontsize=10)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.84, bottom=0.20, wspace=0.06)
    fig.text(
        0.5, 0.005,
        "两种算法在各情景下得到相同路线，故每格仅绘制一条；坐标与道路布局三格一致；" + SIM_NOTE,
        ha="center", va="bottom", fontsize=6.5, color="#5a6472",
    )
    return fig


def figure3(record):
    """图 3 节点规模与单次查询耗时中位数。"""
    fig, ax = plt.subplots(figsize=(WIDTH_IN, WIDTH_IN * 0.62))
    scales = record["scales"]
    series = record["series"]

    for algorithm in ALGO_ORDER:
        values = series[algorithm]
        ys = [values[n]["median_query_ms"] for n in scales]
        ax.plot(scales, ys, color=ALGO_COLORS[algorithm], marker=ALGO_MARKERS[algorithm],
                markersize=5, linewidth=1.8, label=ALGO_LABELS[algorithm])
        # Dijkstra 曲线在上、A* 在下，标签分别向外放，避免低规模处两个数值重叠。
        offset = (0, 8) if algorithm == "dijkstra" else (0, -13)
        for n, y in zip(scales, ys):
            ax.annotate(f"{y:.3f}", (n, y), textcoords="offset points", xytext=offset,
                        ha="center", fontsize=6.5, color=ALGO_COLORS[algorithm])

    ax.set_xlabel("路网节点数", fontsize=9)
    ax.set_ylabel("单次查询耗时中位数（ms）", fontsize=9)
    ax.set_xticks(scales)
    ax.tick_params(labelsize=8)
    ax.grid(True, axis="y", color="#e8ecf1", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.set_title("图 3  路网规模对单次查询耗时的影响", fontsize=10, pad=8)
    fig.subplots_adjust(left=0.14, right=0.97, top=0.90, bottom=0.24)
    fig.text(0.5, 0.02, "每档取 10 组固定查询各自耗时中位数后再取中位数；" + SIM_NOTE,
             ha="center", va="bottom", fontsize=7, color="#5a6472")
    return fig


def figure4(record):
    """图 4 节点规模与扩展节点数，含每档 10 组查询的散点。"""
    fig, ax = plt.subplots(figsize=(WIDTH_IN, WIDTH_IN * 0.62))
    scales = record["scales"]
    series = record["series"]
    scatter = record["per_query_expanded"]

    offsets = {"dijkstra": -38.0, "astar": 38.0}
    for algorithm in ALGO_ORDER:
        values = series[algorithm]
        ys = [values[n]["median_expanded_nodes"] for n in scales]
        color = ALGO_COLORS[algorithm]
        ax.plot(scales, ys, color=color, marker=ALGO_MARKERS[algorithm], markersize=5,
                linewidth=1.8, label=f"{ALGO_LABELS[algorithm]}（中位数）", zorder=4)
        for n in scales:
            points = scatter.get((algorithm, n), [])
            if not points:
                continue
            step = 1 if len(points) == 1 else len(points) - 1
            jittered = [n + offsets[algorithm] * (2 * (i / step) - 1) for i in range(len(points))]
            ax.scatter(jittered, points, s=12, color=color, alpha=0.35, linewidths=0,
                       zorder=3)
        for n, y in zip(scales, ys):
            ax.annotate(f"{y:.0f}", (n, y), textcoords="offset points", xytext=(0, -12),
                        ha="center", fontsize=6.5, color=color)

    for n in scales:
        d = series["dijkstra"][n]["median_expanded_nodes"]
        a = series["astar"][n]["median_expanded_nodes"]
        ax.annotate(
            f"A* 少 {100 * (d - a) / d:.0f}%",
            (n, d),
            textcoords="offset points",
            xytext=(0, 13),
            ha="center",
            fontsize=7,
            color="#7b3f00",
            annotation_clip=False,
        )

    ax.set_xlabel("路网节点数", fontsize=9)
    ax.set_ylabel("扩展节点数（个）", fontsize=9)
    ax.set_xticks(scales)
    ax.set_xlim(min(scales) - 130, max(scales) + 130)
    ax.tick_params(labelsize=8)
    ax.grid(True, axis="y", color="#e8ecf1", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=8, frameon=True, facecolor="white", edgecolor="none",
              framealpha=0.9, loc="upper left")
    ax.set_title("图 4  路网规模对扩展节点数的影响", fontsize=10, pad=14)
    fig.subplots_adjust(left=0.14, right=0.97, top=0.90, bottom=0.24)
    fig.text(0.5, 0.02,
             "折线为中位数，散点为该规模 10 组固定查询的逐次结果（横向抖动仅为避免重叠）；" + SIM_NOTE,
             ha="center", va="bottom", fontsize=7, color="#5a6472")
    return fig


def build_tables(record):
    """表 1、表 2 由汇总 CSV 直接生成，不手工录入任何数字。"""
    summary = record["scenario_summary"]

    def order(row):
        return (SCENARIO_ORDER.index(row["scenario_id"]), ALGO_ORDER.index(row["algorithm"]))

    table1 = [["情景", "算法", "预计通行时间（s）", "路线距离（m）", "较正常情景变化（%）",
               "查询耗时中位数（ms）", "扩展节点数"]]
    for row in sorted(summary, key=order):
        table1.append([
            SCENARIO_LABELS[row["scenario_id"]],
            ALGO_LABELS[row["algorithm"]],
            f"{float(row['total_time_s']):.1f}",
            f"{float(row['total_distance_m']):.0f}",
            f"{float(row['time_change_pct']):+.1f}",
            f"{float(row['median_ms']):.3f}",
            f"{int(float(row['expanded_nodes']))}",
        ])

    table2 = [["网格", "节点数", "查询耗时中位数 Dijkstra / A*（ms）",
               "扩展节点数中位数 Dijkstra / A*（个）", "配对加速比"]]
    for n in record["scales"]:
        table2.append([
            record["graph_ids"][n],
            f"{n}",
            f"{record['series']['dijkstra'][n]['median_query_ms']:.3f} / "
            f"{record['series']['astar'][n]['median_query_ms']:.3f}",
            f"{record['series']['dijkstra'][n]['median_expanded_nodes']:.0f} / "
            f"{record['series']['astar'][n]['median_expanded_nodes']:.0f}",
            f"{record['speedup'][n]:.2f}",
        ])
    return table1, table2


def render_markdown(table1, table2):
    def row(cells):
        return "| " + " | ".join(cells) + " |"

    lines = ["# 表 1  三种交通情景对比", ""]
    lines.append(row(table1[0]))
    lines.append("| " + " | ".join(["---"] * len(table1[0])) + " |")
    lines.extend(row(r) for r in table1[1:])
    lines += ["", "注：预计通行时间为按道路长度与情景有效速度求和的结果；变化率以正常情景为基准；"
                  "查询耗时为 30 批 × 每批多次调用的中位数再取中位数；" + SIM_NOTE + "。", ""]
    lines += ["# 表 2  不同路网规模的性能对比", ""]
    lines.append(row(table2[0]))
    lines.append("| " + " | ".join(["---"] * len(table2[0])) + " |")
    lines.extend(row(r) for r in table2[1:])
    lines += ["", "注：耗时与扩展节点数列为 Dijkstra / A*；配对加速比 = 每个查询先算 "
                  "Dijkstra 与 A* 的耗时比，再取 10 个查询的中位数；" + SIM_NOTE + "。", ""]
    return "\n".join(lines)


def render_tsv(table1, table2):
    lines = ["表 1\t三种交通情景对比", "\t".join(table1[0])]
    lines += ["\t".join(r) for r in table1[1:]]
    lines += ["", "表 2\t不同路网规模的性能对比", "\t".join(table2[0])]
    lines += ["\t".join(r) for r in table2[1:]]
    return "\n".join(lines) + "\n"


def save(fig, stem):
    png = FIGURES / f"{stem}.png"
    svg = FIGURES / f"{stem}.svg"
    fig.savefig(png, dpi=DPI_PNG)
    fig.savefig(svg, format="svg")
    plt.close(fig)
    return png, svg


def describe_routes(record):
    """打印三情景路线差异，供图注和组内核对使用。"""
    routes = record["routes"]
    print("\n三情景路线（Dijkstra 与 A* 结果相同）：")
    for scenario_id in SCENARIO_ORDER:
        route = routes[(scenario_id, "dijkstra")]
        print(f"  {SCENARIO_LABELS[scenario_id]:<6} "
              f"{route['total_time_s']:.1f} s  {route['total_distance_m']:.0f} m  "
              f"扩展节点 {route['expanded_nodes']} 个")
        print(f"         节点：{' → '.join(route['path'])}")
        print(f"         道路：{' '.join(route['road_ids'])}")


def run(args):
    font = pick_font()
    run_dir = resolve_run_dir(args.run_dir)
    print(f"结果目录：{run_dir}")
    print(f"中文字体：{font}")

    coords, roads, scenarios = load_network()
    record = collect(run_dir, coords, roads, scenarios)

    start = record["city_rows"][0]["start"]
    goal = record["city_rows"][0]["goal"]

    FIGURES.mkdir(exist_ok=True)
    saved = []
    saved.append(save(figure1(coords, roads, start, goal), "fig1_road_network"))
    saved.append(save(figure2(record, coords, roads, scenarios, start, goal), "fig2_scenario_routes"))
    saved.append(save(figure3(record), "fig3_scale_time"))
    saved.append(save(figure4(record), "fig4_scale_expanded"))

    table1, table2 = build_tables(record)
    (FIGURES / "tables.md").write_text(render_markdown(table1, table2), encoding="utf-8")
    (FIGURES / "tables.tsv").write_text(render_tsv(table1, table2), encoding="utf-8")

    describe_routes(record)
    print("\n核验通过：路线连通、距离与时间重算一致、规模序列单调、A* 各项指标均低于 Dijkstra。")
    print("\n已生成：")
    for png, svg in saved:
        for path in (png, svg):
            print(f"  {path.relative_to(ROOT)}")
    print(f"  {(FIGURES / 'tables.md').relative_to(ROOT)}")
    print(f"  {(FIGURES / 'tables.tsv').relative_to(ROOT)}")
    print("\nPNG 用于插入 Word，SVG 为矢量源文件；图片需人工目视确认排版后再定稿。")
    return 0


def main():
    parser = argparse.ArgumentParser(description="成员四绘图程序：从正式结果目录生成图 1–图 4 与表 1、表 2。")
    parser.add_argument("--run-dir", default=None,
                        help="指定结果目录；默认取 results/ 下最新的 run_* 目录")
    sys.exit(run(parser.parse_args()))


if __name__ == "__main__":
    main()

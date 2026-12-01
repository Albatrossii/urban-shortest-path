"""Reuse the original plotting code for print-ready paper figures.

The DOCX supplies figure captions and notes, so the in-image titles and
bottom notes are removed here to avoid duplicate captions.  Overlapping
labels are still adjusted as before.
"""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from matplotlib.text import Annotation


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "member3"


def load_plotting():
    path = ROOT / "submissions" / "jiang-yujie" / "plotting.py"
    spec = spec_from_file_location("team_plotting", path)
    plotting = module_from_spec(spec)
    spec.loader.exec_module(plotting)
    plotting.DATA = PROJECT / "data"
    return plotting


def drop_note(fig, prefix):
    for text in list(fig.texts):
        if text.get_text().startswith(prefix):
            text.remove()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="Destination for PNG/SVG files")
    args = parser.parse_args()
    plotting = load_plotting()
    plotting.pick_font()
    run = PROJECT / "results" / "run_20261129_154628_541910"
    coords, roads, scenarios = plotting.load_network()
    record = plotting.collect(run, coords, roads, scenarios)
    start = record["city_rows"][0]["start"]
    goal = record["city_rows"][0]["goal"]

    figure1 = plotting.figure1(coords, roads, start, goal)
    figure1.axes[0].set_title("")
    for text in list(figure1.axes[0].texts):
        if text.get_text().startswith("坐标单位为米"):
            text.remove()

    figure2 = plotting.figure2(record, coords, roads, scenarios, start, goal)
    for ax in figure2.axes:
        labels = {item.get_text(): item for item in ax.texts if isinstance(item, Annotation)}
        labels[f"{start}起"].set_text(start)
        labels[f"{start}起"].set_position((3, 6))
        labels[f"{start}起"].set_ha("left")
        labels[f"{goal}终"].set_text(goal)
        labels[f"{goal}终"].set_position((-4, 5))
        labels[f"{goal}终"].set_ha("right")
    if figure2._suptitle is not None:
        figure2._suptitle.remove()
    drop_note(figure2, "两种算法在各情景下得到相同路线")

    first_size = record["scales"][0]
    figure3 = plotting.figure3(record)
    time_at_first_size = record["series"]["astar"][first_size]["median_query_ms"]
    (time_label,) = (item for item in figure3.axes[0].texts if isinstance(item, Annotation)
                     and item.xy == (first_size, time_at_first_size))
    time_label.set_position((13, 20))
    time_label.set_ha("left")
    figure3.axes[0].set_title("")
    drop_note(figure3, "每档取 10 组固定查询")

    figure4 = plotting.figure4(record)
    ax = figure4.axes[0]
    for algorithm, offset, align in (("dijkstra", (-8, 1), "right"), ("astar", (13, -4), "left")):
        y = record["series"][algorithm][first_size]["median_expanded_nodes"]
        (label,) = (item for item in ax.texts if isinstance(item, Annotation)
                    and item.xy == (first_size, y) and item.get_text() == f"{y:.0f}")
        label.set_position(offset)
        label.set_ha(align)
    ax.set_title("")
    drop_note(figure4, "折线为中位数")

    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    figures = (("fig1_road_network", figure1), ("fig2_scenario_routes", figure2),
               ("fig3_scale_time", figure3), ("fig4_scale_expanded", figure4))
    for stem, fig in figures:
        fig.savefig(output / f"{stem}.png", dpi=plotting.DPI_PNG,
                    bbox_inches="tight", pad_inches=0.05, facecolor="white")
        fig.savefig(output / f"{stem}.svg", format="svg",
                    bbox_inches="tight", pad_inches=0.05, facecolor="white")
        plotting.plt.close(fig)
    print(output)


if __name__ == "__main__":
    main()

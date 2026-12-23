"""Generate the published model comparison and test-complexity figures."""

from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, PURPLE, INK, MUTED, GRID = "#2563eb", "#7c3aed", "#172033", "#5f6b7a", "#d9e0e8"


def _svg(figure: plt.Figure) -> str:
    output = io.StringIO()
    figure.savefig(output, format="svg", metadata={"Date": None, "Creator": "ACE-FinQA"})
    plt.close(figure)
    return "\n".join(line.rstrip() for line in output.getvalue().splitlines()) + "\n"


def _style(axis: plt.Axes) -> None:
    axis.set_axisbelow(True)
    axis.yaxis.grid(True, color=GRID, linewidth=0.7)
    axis.tick_params(axis="both", length=0, pad=9, colors=INK)
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.set_ylim(0, 100)
    axis.set_yticks(range(0, 101, 20), [f"{tick}%" for tick in range(0, 101, 20)])


def _comparison() -> str:
    manifest = json.loads((ROOT / "results/manifest.json").read_text(encoding="utf-8"))
    result = manifest["primary_result"]
    figure, axis = plt.subplots(figsize=(10, 4.8))
    figure.subplots_adjust(left=0.10, right=0.96, top=0.72, bottom=0.22)
    _style(axis)
    for offset, key, color, label in (
        (-0.18, "baseline", BLUE, "Qwen3-8B FS-9"),
        (0.18, "ace_finqa", PURPLE, "ACE-FinQA"),
    ):
        values = [result[key][f"{metric}_accuracy_pct"] for metric in ("execution", "program")]
        positions = [index + offset for index in (0, 1)]
        axis.bar(positions, values, width=0.31, color=color, label=label)
        for x, value in zip(positions, values, strict=True):
            axis.text(x, value + 2, f"{value:.2f}%", ha="center", color=INK, fontsize=11)
    axis.set_xticks([0, 1], ["Execution accuracy", "Program accuracy"])
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=2, frameon=False)
    figure.text(
        0.07,
        0.92,
        "Financial reasoning with an adaptive playbook",
        fontsize=17,
        weight="bold",
        color=INK,
    )
    figure.text(0.07, 0.85, "FinQA | 1,147 test questions | annotated evidence", color=MUTED)
    delta = result["displayed_rate_difference"]
    figure.text(
        0.07,
        0.07,
        f"EA difference +{delta['execution_accuracy_points']:.2f} pp | "
        f"PA difference +{delta['program_accuracy_points']:.2f} pp",
        color=MUTED,
    )
    return _svg(figure)


def _complexity() -> str:
    with (ROOT / "results/tables/by_complexity.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    figure, axis = plt.subplots(figsize=(10, 4.8))
    figure.subplots_adjust(left=0.10, right=0.96, top=0.72, bottom=0.22)
    _style(axis)
    for offset, key, color, label in (
        (-0.18, "baseline_ea_pct", BLUE, "Qwen3-8B FS-9"),
        (0.18, "ace_ea_pct", PURPLE, "ACE-FinQA"),
    ):
        values = [float(row[key]) for row in rows]
        positions = [index + offset for index in range(len(rows))]
        axis.bar(positions, values, width=0.31, color=color, label=label)
        for x, value in zip(positions, values, strict=True):
            axis.text(x, value + 2, f"{value:.2f}", ha="center", color=INK, fontsize=9)
    axis.set_xticks(
        range(len(rows)),
        [f"Steps: {row['complexity']}\nn={row['questions']}" for row in rows],
    )
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=2, frameon=False)
    figure.text(
        0.07, 0.92, "Execution accuracy by program length", fontsize=17, weight="bold", color=INK
    )
    figure.text(0.07, 0.85, "FinQA | same 1,147 test questions as the main result", color=MUTED)
    figure.text(
        0.07, 0.05, "Buckets use the number of operations in each gold program.", color=MUTED
    )
    return _svg(figure)


def generated_figures() -> dict[str, str]:
    with plt.rc_context(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "ace-finqa-published-v1",
            "font.family": "DejaVu Sans",
            "font.size": 11,
        }
    ):
        return {"model_comparison.svg": _comparison(), "complexity_gain.svg": _complexity()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, content in generated_figures().items():
        target = ROOT / "results/figures" / name
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Figure is missing or stale: {name}")
        else:
            target.write_text(content, encoding="utf-8", newline="\n")
    print("Figures match the published result record.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Reproduce paired prediction analysis and the report-local retrieval benchmark."""

from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

from ace_finqa.comparison import compare_reports
from ace_finqa.data import load_split, sha256_file
from ace_finqa.evaluation import evaluate_files
from ace_finqa.retrieval import benchmark_retrieval


def artifacts(root: Path) -> dict[str, str]:
    manifest = json.loads((root / "results/manifest.json").read_text(encoding="utf-8"))
    primary_table = io.StringIO(newline="")
    primary_writer = csv.writer(primary_table, lineterminator="\n")
    primary_writer.writerow(
        [
            "method",
            "metric_profile",
            "total",
            "execution_correct",
            "program_correct",
            "execution_accuracy_pct",
            "program_accuracy_pct",
        ]
    )
    for key in ("baseline", "ace_finqa"):
        result = manifest["primary_result"][key]
        primary_writer.writerow(
            [
                result["name"],
                result["metric_profile"],
                result["total"],
                result["execution_correct"],
                result["program_correct"],
                f"{result['execution_accuracy_pct']:.2f}",
                f"{result['program_accuracy_pct']:.2f}",
            ]
        )
    reports = []
    for name in ("qwen3_baseline", "ace_finqa"):
        report = evaluate_files(
            root / "data/finqa/test.json", root / f"results/predictions/{name}.jsonl"
        )
        report.dataset_path = "data/finqa/test.json"
        report.predictions_path = f"results/predictions/{name}.jsonl"
        reports.append(report)
    baseline, ace = reports
    comparison = compare_reports(baseline, ace)
    retrieval = {"schema": "ace-finqa.retrieval-study.v1", "splits": {}}
    for split in ("dev", "test"):
        data_file = root / f"data/finqa/{split}.json"
        study = benchmark_retrieval(load_split(data_file))
        study["dataset_sha256"] = sha256_file(data_file)
        retrieval["splits"][split] = study
    changes = [
        {
            "schema": "ace-finqa.paired-change.v1",
            "metric_profile": "strict-v1",
            "index": before.index,
            "sample_id": before.sample_id,
            "question": before.question,
            "gold_program": before.gold_program,
            "gold_answer": before.gold_answer,
            "baseline": {
                "program": before.predicted_program,
                "answer": before.predicted_answer,
                "ea": before.execution_accuracy,
                "pa": before.program_accuracy,
            },
            "ace": {
                "program": after.predicted_program,
                "answer": after.predicted_answer,
                "ea": after.execution_accuracy,
                "pa": after.program_accuracy,
            },
        }
        for before, after in zip(baseline.details, ace.details, strict=True)
        if (before.execution_accuracy, before.program_accuracy)
        != (after.execution_accuracy, after.program_accuracy)
    ]
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(
        [
            "method",
            "metric_profile",
            "total",
            "execution_correct",
            "program_correct",
            "execution_accuracy_pct",
            "program_accuracy_pct",
            "invalid_programs",
        ]
    )
    for label, report in zip(("Qwen3-8B FS-9", "ACE-FinQA"), reports, strict=True):
        c = report.counts
        writer.writerow(
            [
                label,
                "strict-v1",
                c["total"],
                c["execution_correct"],
                c["program_correct"],
                f"{100 * c['execution_correct'] / c['total']:.2f}",
                f"{100 * c['program_correct'] / c['total']:.2f}",
                c["invalid_programs"],
            ]
        )

    def encoded(value: object) -> str:
        return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

    return {
        "results/tables/test_results.csv": primary_table.getvalue(),
        "results/analysis/paired_comparison.json": encoded(comparison),
        "results/analysis/retrieval_benchmark.json": encoded(retrieval),
        "results/analysis/paired_changes.jsonl": "".join(
            json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in changes
        ),
        "results/analysis/test_metrics.csv": table.getvalue(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    for relative, content in artifacts(root).items():
        target = root / relative
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Analysis is missing or stale: {relative}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
    print("Paired analysis and retrieval benchmark are reproducible.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

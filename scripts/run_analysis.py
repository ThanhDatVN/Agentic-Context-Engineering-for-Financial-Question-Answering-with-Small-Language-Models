"""Reproduce the single published result record and evidence retrieval measurements."""

from __future__ import annotations

import argparse
import csv
import io
import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ace_finqa.data import load_split, sha256_file
from ace_finqa.dsl import parse_program
from ace_finqa.evaluation import evaluate_files, load_predictions, normalize_predictions
from ace_finqa.retrieval import benchmark_retrieval


def baseline_outcomes(
    samples: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Preserve the original baseline judgments instead of rescoring its programs."""
    predictions = normalize_predictions(records, dataset_size=len(samples))
    source = {int(row["index"]): row for row in records}
    outcomes = []
    for prediction in predictions:
        sample = samples[prediction.index]
        if prediction.sample_id != sample.get("id"):
            raise ValueError(f"Baseline sample ID mismatch at index {prediction.index}")
        evaluation = source[prediction.index].get("evaluation", {})
        if evaluation.get("metric_profile") != "legacy-notebook":
            raise ValueError("Baseline records must preserve their original notebook judgments")
        for metric in ("execution_accuracy", "program_accuracy"):
            if type(evaluation.get(metric)) is not bool:
                raise ValueError(f"Baseline {metric} must be a boolean")
        steps = len(parse_program(sample["qa"]["program"]))
        outcomes.append(
            {
                "index": prediction.index,
                "sample_id": prediction.sample_id,
                "program": prediction.program,
                "execution_accuracy": evaluation["execution_accuracy"],
                "program_accuracy": evaluation["program_accuracy"],
                "complexity": str(steps) if steps < 5 else "5+",
                "operator": parse_program(sample["qa"]["program"])[0].operation,
            }
        )
    return outcomes


def summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    ea = sum(row["execution_accuracy"] for row in rows)
    pa = sum(row["program_accuracy"] for row in rows)
    return {
        "total": total,
        "execution_correct": ea,
        "program_correct": pa,
        "execution_accuracy_pct": round(100 * ea / total, 2),
        "program_accuracy_pct": round(100 * pa / total, 2),
    }


def csv_text(fields: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(
        {key: f"{value:.2f}" if key.endswith("_pct") else value for key, value in row.items()}
        for row in rows
    )
    return stream.getvalue()


def artifacts(root: Path) -> dict[str, str]:
    manifest = json.loads((root / "results/manifest.json").read_text(encoding="utf-8"))
    samples = load_split(root / "data/finqa/test.json")
    baseline = baseline_outcomes(
        samples, load_predictions(root / "results/predictions/qwen3_baseline.jsonl")
    )
    ace_report = evaluate_files(
        root / "data/finqa/test.json", root / "results/predictions/ace_finqa.jsonl"
    )
    ace = [
        {
            "index": row.index,
            "sample_id": row.sample_id,
            "program": row.predicted_program,
            "execution_accuracy": row.execution_accuracy,
            "program_accuracy": row.program_accuracy,
            "complexity": row.complexity,
            "operator": parse_program(samples[row.index]["qa"]["program"])[0].operation,
        }
        for row in ace_report.details
    ]
    methods = {"baseline": baseline, "ace_finqa": ace}
    evaluation = {
        "schema": "ace-finqa.published-evaluation.v1",
        "result_profile": "published-v1",
        "dataset_sha256": sha256_file(root / "data/finqa/test.json"),
        "methods": {},
    }
    table_rows = []
    for key, rows in methods.items():
        counts = summary(rows)
        declared = manifest["primary_result"][key]
        for field, value in counts.items():
            if declared[field] != value:
                raise ValueError(f"Published {key}.{field} differs from its source evidence")
        evaluation["methods"][key] = {
            "name": declared["name"],
            "metric_profile": declared["metric_profile"],
            "counts": counts,
        }
        table_rows.append({"method": declared["name"], **counts})
    breakdowns = {}
    for grouping in ("complexity", "operator"):
        grouped = {}
        for key, rows in methods.items():
            buckets = defaultdict(list)
            for row in rows:
                buckets[row[grouping]].append(row)
            grouped[key] = {bucket: summary(values) for bucket, values in sorted(buckets.items())}
        breakdowns[grouping] = grouped
    evaluation["by_complexity"] = breakdowns["complexity"]
    evaluation["by_operator"] = breakdowns["operator"]
    cases = [
        {
            "schema": "ace-finqa.published-case.v1",
            "metric_profile": "published-v1",
            "index": before["index"],
            "sample_id": before["sample_id"],
            "question": samples[before["index"]]["qa"]["question"],
            "baseline": {
                k: before[k] for k in ("program", "execution_accuracy", "program_accuracy")
            },
            "ace_finqa": {
                k: after[k] for k in ("program", "execution_accuracy", "program_accuracy")
            },
        }
        for before, after in zip(baseline, ace, strict=True)
    ]
    retrieval = {"schema": "ace-finqa.retrieval-study.v1", "splits": {}}
    for split in ("dev", "test"):
        data_file = root / f"data/finqa/{split}.json"
        study = benchmark_retrieval(load_split(data_file))
        study["dataset_sha256"] = sha256_file(data_file)
        retrieval["splits"][split] = study
    outputs = {
        "results/tables/test_results.csv": csv_text(
            [
                "method",
                "total",
                "execution_correct",
                "program_correct",
                "execution_accuracy_pct",
                "program_accuracy_pct",
            ],
            table_rows,
        ),
        "results/analysis/evaluation.json": json.dumps(evaluation, indent=2, ensure_ascii=False)
        + "\n",
        "results/analysis/retrieval_benchmark.json": json.dumps(retrieval, indent=2) + "\n",
        "results/analysis/test_cases.jsonl": "".join(
            json.dumps(row, ensure_ascii=False) + "\n" for row in cases
        ),
    }
    for grouping, grouped in breakdowns.items():
        rows = []
        for bucket, before in grouped["baseline"].items():
            after = grouped["ace_finqa"][bucket]
            rows.append(
                {
                    grouping: bucket,
                    "questions": before["total"],
                    "baseline_ea_pct": before["execution_accuracy_pct"],
                    "ace_ea_pct": after["execution_accuracy_pct"],
                    "baseline_pa_pct": before["program_accuracy_pct"],
                    "ace_pa_pct": after["program_accuracy_pct"],
                }
            )
        outputs[f"results/tables/by_{grouping}.csv"] = csv_text(
            [
                grouping,
                "questions",
                "baseline_ea_pct",
                "ace_ea_pct",
                "baseline_pa_pct",
                "ace_pa_pct",
            ],
            rows,
        )
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for relative, content in artifacts(args.root.resolve()).items():
        target = args.root.resolve() / relative
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Result is missing or stale: {relative}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
    print("Published results, breakdowns and retrieval measurements are reproducible.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

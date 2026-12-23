"""Check the single published result record, its sources, figures and documentation."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

EXPECTED_RESULTS = {
    "baseline": {
        "total": 1147,
        "execution_correct": 683,
        "program_correct": 604,
        "execution_accuracy_pct": 59.55,
        "program_accuracy_pct": 52.66,
    },
    "ace_finqa": {
        "total": 1147,
        "execution_correct": 777,
        "program_correct": 687,
        "execution_accuracy_pct": 67.74,
        "program_accuracy_pct": 59.90,
    },
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _expect(issues: list[str], label: str, actual: Any, expected: Any) -> None:
    if actual != expected:
        issues.append(f"{label}: expected {expected!r}, found {actual!r}")


def _check_manifest(root: Path, issues: list[str]) -> None:
    manifest = _load_json(root / "results/manifest.json")
    evaluation = _load_json(root / "results/analysis/evaluation.json")
    _expect(issues, "manifest schema", manifest["schema"], "ace-finqa.results.v3")
    _expect(issues, "result profile", manifest["result_profile"], "published-v1")
    for key, expected in EXPECTED_RESULTS.items():
        result = manifest["primary_result"][key]
        observed = evaluation["methods"][key]["counts"]
        for field, value in expected.items():
            _expect(issues, f"{key}.{field}", result[field], value)
            _expect(issues, f"source {key}.{field}", observed[field], value)
        for metric in ("execution", "program"):
            _expect(
                issues,
                f"{key} {metric} arithmetic",
                result[f"{metric}_accuracy_pct"],
                round(100 * result[f"{metric}_correct"] / result["total"], 2),
            )
        for grouping in ("by_complexity", "by_operator"):
            buckets = evaluation[grouping][key]
            for field in ("total", "execution_correct", "program_correct"):
                _expect(
                    issues,
                    f"{key} {grouping} {field}",
                    sum(row[field] for row in buckets.values()),
                    expected[field],
                )
    for metric in ("execution", "program"):
        primary = manifest["primary_result"]
        _expect(
            issues,
            f"{metric} displayed difference",
            primary["displayed_rate_difference"][f"{metric}_accuracy_points"],
            round(
                primary["ace_finqa"][f"{metric}_accuracy_pct"]
                - primary["baseline"][f"{metric}_accuracy_pct"],
                2,
            ),
        )
    for label, details in {**manifest["prediction_files"], **manifest["playbook_files"]}.items():
        path = root / details["path"]
        _expect(
            issues,
            f"{label} SHA-256",
            hashlib.sha256(path.read_bytes()).hexdigest(),
            details["sha256"],
        )
        if "records" in details:
            _expect(
                issues,
                f"{label} records",
                len(path.read_text(encoding="utf-8").splitlines()),
                details["records"],
            )
    for section in ("tables", "figures"):
        for relative in manifest[section].values():
            if not (root / "results" / relative).is_file():
                issues.append(f"Missing {section}: {relative}")
    for relative in manifest["analysis_files"]:
        if not (root / "results" / relative).is_file():
            issues.append(f"Missing analysis: {relative}")
    with (root / "results/tables/test_results.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    _expect(issues, "published table rows", len(rows), 2)
    for row, key in zip(rows, ("baseline", "ace_finqa"), strict=False):
        for field, expected in EXPECTED_RESULTS[key].items():
            _expect(issues, f"table {key}.{field}", float(row[field]), expected)
    allowed_csv = {Path(value).name for value in manifest["tables"].values()}
    for path in (root / "results/tables").glob("*.csv"):
        if path.name not in allowed_csv:
            issues.append(f"Unregistered result table: {path.name}")
    allowed_svg = {Path(value).name for value in manifest["figures"].values()}
    for path in (root / "results/figures").glob("*.svg"):
        if path.name not in allowed_svg:
            issues.append(f"Unregistered result figure: {path.name}")


def _check_notebooks(root: Path, issues: list[str]) -> None:
    expected_fragments = {
        "01_qwen3_baseline.ipynb": (
            '"metric_profile": "notebook-diagnostic"',
            'model_name             = "unsloth/Qwen3-8B-bnb-4bit"',
            "RANDOM_SEED = 42",
            "max_seq_length         = 4096",
            "load_in_4bit           = True",
            "def check_ea(predicted, gold, decimal_places=5)",
            "_STRICT_TABLE_FIXTURE",
        ),
        "02_ace_finqa.ipynb": (
            'MODEL_NAME = "unsloth/Qwen3-8B-bnb-4bit"',
            "RANDOM_SEED = 42",
            "MAX_SEQ_LENGTH = 4096",
            "load_in_4bit           = True",
            "EA_DECIMAL_PLACES     = 5",
            "def check_ea(predicted, gold, decimal_places=5)",
            "_STRICT_TABLE_FIXTURE",
            'HYBRID_MODEL_REFLECTOR  = "gpt-4o-mini"',
            "TRAIN_SUBSET     = 600",
            "NUM_EPOCHS            = 1",
            "Fill a short quota",
            "MAX_VERIFY_ROUNDS = 3",
            'ACE_FINQA_VERIFY_REQUIRE_PA", "1"',
            'response_format={"type": "json_object"}',
            "passed = ea and pa",
            "'metric_profile': 'notebook-diagnostic'",
        ),
    }
    forbidden_fragments = {
        "01_qwen3_baseline.ipynb": (
            "historical experiment",
            "df = pd.DataFrame()",
            "tol=0.01",
            "replace('%','')",
            "thesis_baseline",
        ),
        "02_ace_finqa.ipynb": (
            "historical experiment",
            'ACE_FINQA_VERIFY_REQUIRE_PA", "0"',
            "retry_temp",
            "last_round_relaxed",
            "Final-round similarity fallback",
            "load_in_4bit           = False",
            "NUM_EPOCHS            = 2",
            "USE_BARE_PROMPT",
            "EA_TOLERANCE",
            "df = pd.DataFrame()",
            "tol=0.01",
            "replace('%','')",
            "ACE_thesis",
        ),
    }
    for name, fragments in expected_fragments.items():
        notebook = _load_json(root / "notebooks" / name)
        _expect(
            issues,
            f"{name} structure version",
            notebook.get("metadata", {}).get("ace_finqa_structure_version"),
            2,
        )
        source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"])
        for fragment in fragments:
            if fragment not in source:
                issues.append(f"{name}: missing canonical fragment {fragment!r}")
        for fragment in forbidden_fragments[name]:
            if fragment in source:
                issues.append(f"{name}: contains conflicting fragment {fragment!r}")

        prompt_examples = source.count("\nQ:")
        if prompt_examples != 9:
            issues.append(f"{name}: expected exactly nine FS-9 prompt examples")


def _check_public_documents(root: Path, issues: list[str]) -> None:
    for relative in ("README.md", "results/report.md", "results/README.md"):
        text = (root / relative).read_text(encoding="utf-8")
        for value in ("67.74%", "59.90%", "59.55%", "52.66%"):
            if value not in text:
                issues.append(f"{relative}: missing published result {value}")
    documents = [
        *root.glob("*.md"),
        *(root / "docs").glob("*.md"),
        *(root / "results").rglob("*.md"),
        root / "data/README.md",
        root / "notebooks/README.md",
        root / "playbooks/README.md",
    ]
    for path in documents:
        text = path.read_text(encoding="utf-8")
        for stale in ("68.06%", "61.90%", "63.12%", "55.97%", "same-evaluator", "mixed-protocol"):
            if stale in text:
                issues.append(f"{path.relative_to(root)}: stale result reference {stale}")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            target = target.split("#", 1)[0]
            if target and "://" not in target and not target.startswith("mailto:"):
                if not (path.parent / target).exists():
                    issues.append(f"{path.relative_to(root)}: broken local link {target}")


def check_repository(root: Path) -> list[str]:
    issues = []
    _check_manifest(root, issues)
    _check_notebooks(root, issues)
    _check_public_documents(root, issues)
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    issues = check_repository(args.root.resolve())
    if issues:
        print("Repository consistency check failed:")
        for issue in issues:
            print(f"  - {issue}")
        return 1
    print("The published result record, source counts, tables, figures and documentation agree.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

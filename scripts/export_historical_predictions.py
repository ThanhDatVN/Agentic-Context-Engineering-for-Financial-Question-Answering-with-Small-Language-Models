"""Export aligned prediction programs from the retained Git blobs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from audit_historical_results import _git_object

from ace_finqa.data import load_split
from ace_finqa.evaluation import normalize_predictions


def export(root: Path, *, check: bool = False) -> None:
    manifest = json.loads((root / "results/manifest.json").read_text(encoding="utf-8"))
    evidence = manifest["historical_evidence"]
    samples = load_split(root / "data/finqa/test.json")
    source = evidence["files"]["selected_playbook"]
    blob = _git_object(root, evidence["git_commit"], source["path_at_commit"])
    if hashlib.sha256(blob).hexdigest() != source["sha256"]:
        raise ValueError("Selected playbook source hash mismatch")
    target = root / "playbooks/finqa_qwen3_8b.txt"
    if check:
        if not target.is_file() or target.read_bytes() != blob:
            raise ValueError("Selected playbook export is missing or stale")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
    for label, filename in (
        ("baseline_records", "qwen3_baseline.jsonl"),
        ("ace_records", "ace_finqa.jsonl"),
    ):
        source = evidence["files"][label]
        blob = _git_object(root, evidence["git_commit"], source["path_at_commit"])
        if hashlib.sha256(blob).hexdigest() != source["sha256"]:
            raise ValueError(f"Source hash mismatch: {label}")
        text = blob.decode("utf-8-sig")
        rows = (
            list(csv.DictReader(io.StringIO(text)))
            if label == "baseline_records"
            else [json.loads(line) for line in text.splitlines() if line.strip()]
        )
        for row in rows:
            index = int(row["idx"])
            full_question = samples[index]["qa"]["question"]
            source_question = row.get("question")
            # The ACE logger stored question[:80]; index and full gold program
            # provide the remaining alignment checks for these source records.
            if source_question != full_question and not (
                label == "ace_records" and source_question == full_question[:80]
            ):
                raise ValueError(f"Source question mismatch in {label} at {index}")
            if row.get("gold_prog") != samples[index]["qa"]["program"]:
                raise ValueError(f"Source gold program mismatch in {label} at {index}")
        predictions = normalize_predictions(rows, dataset_size=len(samples))
        source_rows = {int(row["idx"]): row for row in rows}
        exported = []
        for prediction in predictions:
            record = {
                "schema": "ace-finqa.published-prediction.v1",
                "metric_profile": "published-v1",
                "index": prediction.index,
                "sample_id": samples[prediction.index]["id"],
                "program": prediction.program,
            }
            if label == "baseline_records":
                original = source_rows[prediction.index]
                for field in ("ea_match", "pa_match"):
                    if original[field] not in {"True", "False"}:
                        raise ValueError(f"Invalid original baseline flag: {field}")
                record["evaluation"] = {
                    "metric_profile": "legacy-notebook",
                    "execution_accuracy": original["ea_match"] == "True",
                    "program_accuracy": original["pa_match"] == "True",
                }
            exported.append(record)
        content = "".join(
            json.dumps(
                record,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            + "\n"
            for record in exported
        )
        target = root / "results/predictions" / filename
        if check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Export is missing or stale: {target}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    export(args.root.resolve(), check=args.check)
    print("Prediction and playbook exports match the retained source artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

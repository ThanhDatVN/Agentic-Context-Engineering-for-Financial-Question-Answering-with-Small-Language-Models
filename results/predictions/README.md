# Saved test predictions

Both files contain all 1,147 test programs, aligned by `index` and `sample_id`.

- [`qwen3_baseline.jsonl`](qwen3_baseline.jsonl) includes the original notebook's boolean EA/PA judgments in `evaluation`. These reproduce the published baseline.
- [`ace_finqa.jsonl`](ace_finqa.jsonl) contains the saved ACE programs, which are executed by the repository evaluator when reproducing the published result.

The [manifest](../manifest.json) records exported-file hashes, original blob hashes and the source commit. `scripts/export_historical_predictions.py` verifies source indices, questions and gold programs before exporting. The original ACE logger stored 80-character question prefixes; alignment additionally checks the full gold program and restores the dataset ID.

Run `python scripts/export_historical_predictions.py --check` with full Git history to verify these exports. Run `python scripts/run_analysis.py --check` to reproduce the published result from the exported evidence.

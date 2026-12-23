# Saved test predictions

Each JSONL file contains all 1,147 FinQA test predictions as `index`, `sample_id`, and `program`. Missing programs remain `null`; evaluation counts them as incorrect. Stored notebook EA/PA flags are excluded.

- [`qwen3_baseline.jsonl`](qwen3_baseline.jsonl): baseline programs from the retained `all_records.csv`.
- [`ace_finqa.jsonl`](ace_finqa.jsonl): ACE programs from the retained `test_detail.jsonl`.

[`../manifest.json`](../manifest.json) records exported-file hashes, original Git blob hashes and the source commit. `scripts/export_historical_predictions.py` validates indices, source questions and full gold programs before exporting. The original ACE logger truncated questions to 80 characters; the exporter checks that exact prefix and recovers the full question and ID from the dataset.

```bash
python scripts/export_historical_predictions.py --check
ace-finqa compare --data-file data/finqa/test.json --baseline results/predictions/qwen3_baseline.jsonl --candidate results/predictions/ace_finqa.jsonl --pretty
```

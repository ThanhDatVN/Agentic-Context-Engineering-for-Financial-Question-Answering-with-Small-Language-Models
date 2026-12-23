# Results

Start with the [report](report.md). The primary result is computed from the saved test programs with `strict-v1`: **67.74% execution accuracy / 59.90% program accuracy** for ACE-FinQA, compared with **63.12% / 55.97%** for Qwen3-8B FS-9.

| Directory / file | Role |
|---|---|
| [`predictions/`](predictions/) | All 1,147 prediction programs per method, with dataset IDs |
| [`analysis/`](analysis/) | Paired statistics, changed examples, test metrics, retrieval benchmark |
| [`tables/`](tables/) | Chapter 4 transcriptions using the original thesis reporting protocol |
| [`figures/`](figures/) | SVGs generated from analysis or thesis tables, identified by caption |
| [`manifest.json`](manifest.json) | Result counts, hashes, source artifacts and run configurations |

Recompute analysis with `python scripts/run_analysis.py`; verify without writing with `--check`. Export the source prediction programs again with `python scripts/export_historical_predictions.py` (requires full Git history). New model runs belong under `outputs/`.

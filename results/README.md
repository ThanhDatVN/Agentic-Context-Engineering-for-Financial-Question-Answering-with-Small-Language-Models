# Results

Start with the [report](report.md). The original reported baseline is **59.55% execution accuracy / 52.66% program accuracy**. ACE-FinQA remains **67.74% / 59.90%** under `strict-v1`. Each method's evaluator is labeled in the primary table; their displayed-rate differences are +8.19 EA points / +7.24 PA points.

The [same-evaluator diagnostics](analysis/report.md) rescore both prediction sets with `strict-v1` for paired analysis and do not replace the original baseline.

| Directory / file | Role |
|---|---|
| [`predictions/`](predictions/) | All 1,147 prediction programs per method, with dataset IDs |
| [`analysis/`](analysis/) | Paired statistics, changed examples, test metrics, retrieval benchmark |
| [`tables/`](tables/) | Primary test table and Chapter 4 transcriptions, labeled by evaluation protocol |
| [`figures/`](figures/) | SVGs generated from analysis or thesis tables, identified by caption |
| [`manifest.json`](manifest.json) | Result counts, hashes, source artifacts and run configurations |

Recompute analysis with `python scripts/run_analysis.py`; verify without writing with `--check`. Export the source prediction programs again with `python scripts/export_historical_predictions.py` (requires full Git history). New model runs belong under `outputs/`.

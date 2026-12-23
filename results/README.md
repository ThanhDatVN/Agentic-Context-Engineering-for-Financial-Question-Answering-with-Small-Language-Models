# Results

The published FinQA test result is **59.55% EA / 52.66% PA** for Qwen3-8B FS-9 and **67.74% EA / 59.90% PA** for ACE-FinQA. The difference between displayed rates is **+8.19 EA points / +7.24 PA points**.

Start with the [report](report.md). All tables and figures use the counts recorded in [`manifest.json`](manifest.json).

| Path | Contents |
|---|---|
| [`tables/`](tables/) | Test metrics, program-length and operation breakdowns |
| [`figures/`](figures/) | Model comparison and test-complexity figures |
| [`analysis/`](analysis/) | Aggregate counts, per-question outcomes, retrieval measurements |
| [`predictions/`](predictions/) | All 1,147 saved programs per method and original baseline judgments |

Run `python scripts/run_analysis.py --check` and `python scripts/generate_result_figures.py --check` to verify the result record. New experiment outputs belong under `outputs/`.

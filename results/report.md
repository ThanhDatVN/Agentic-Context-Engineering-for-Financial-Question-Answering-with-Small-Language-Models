# ACE-FinQA results

## FinQA test results

The published result record covers **1,147 questions** with annotated `gold_inds` evidence.

| Method | Correct execution | EA | Correct program | PA |
|---|---:|---:|---:|---:|
| Qwen3-8B FS-9 | 683 | 59.55% | 604 | 52.66% |
| ACE-FinQA | 777 | 67.74% | 687 | 59.90% |

The difference between the displayed rates is **+8.19 EA points** and **+7.24 PA points**. The calculation uses the two-decimal percentages shown above.

![FinQA model comparison](figures/model_comparison.svg)

## Results by program length

All rows below use the same 1,147-question test set and the same result record as the main table.

| Gold-program steps | Questions | Baseline EA | ACE EA | Baseline PA | ACE PA |
|---|---:|---:|---:|---:|---:|
| 1 | 654 | 59.79% | 70.34% | 56.27% | 63.91% |
| 2 | 409 | 63.08% | 68.95% | 54.28% | 62.10% |
| 3 | 55 | 52.73% | 54.55% | 18.18% | 18.18% |
| 4 | 10 | 30.00% | 30.00% | 30.00% | 30.00% |
| 5+ | 19 | 10.53% | 10.53% | 5.26% | 10.53% |

![Execution accuracy by program length](figures/complexity_gain.svg)

The largest EA differences appear in the 1-step and 2-step groups. The 4-step and 5+-step groups contain 10 and 19 questions. The full operation breakdown is available in [`tables/by_operator.csv`](tables/by_operator.csv).

## Evidence retrieval

BM25 ranks sentences and table rows within each question's supplied report. Ranking uses the question and report text; `gold_inds`, gold programs, answers and stored retriever scores do not enter ranking. Column headers accompany table rows. Gold evidence IDs are consulted afterward to measure recall.

| Split | k | Macro evidence recall | All evidence recovered | Mean selected characters |
|---|---:|---:|---:|---:|
| dev | 1 | 43.08% | 30.12% | 150.25 |
| dev | 3 | 70.92% | 56.06% | 455.40 |
| dev | 5 | 82.36% | 70.78% | 755.69 |
| dev | 10 | 92.50% | 87.20% | 1518.32 |
| test | 1 | 44.34% | 32.00% | 156.96 |
| test | 3 | 69.85% | 55.45% | 470.54 |
| test | 5 | 80.70% | 69.40% | 777.21 |
| test | 10 | 90.16% | 82.82% | 1546.05 |

Macro recall averages the fraction of annotated facts retrieved for each question. Complete recovery requires every annotated evidence ID. At top-5, all evidence is recovered for **796/1,147 test questions (69.40%)**, while selected evidence characters are reduced by **81.37%** relative to the same full-report serializer. These measurements cover evidence retrieval; generated-answer accuracy with retrieved context requires inference using that context.

## Reproduce the result record

```bash
python scripts/run_analysis.py --check
python scripts/check_consistency.py
python scripts/generate_result_figures.py --check
python scripts/export_historical_predictions.py --check  # full Git history
python scripts/audit_historical_results.py               # source verification
```

[`manifest.json`](manifest.json) records the counts, scoring sources, prediction hashes and run settings. [`analysis/evaluation.json`](analysis/evaluation.json) stores the aggregate and subgroup counts. [`analysis/test_cases.jsonl`](analysis/test_cases.jsonl) contains every question's programs and EA/PA outcomes. The [methodology](../docs/methodology.md#evaluation) describes score calculation; the [experiment guide](../docs/reproducibility.md) explains how to run new inference.

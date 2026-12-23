# Experimental results

## Test results

FinQA test split, **1,147 questions**, with annotated `gold_inds` evidence. The baseline retains the original notebook's reported result. ACE retains the current `strict-v1` result.

| Method | Correct execution | EA | Correct program | PA | Evaluation |
|---|---:|---:|---:|---:|---|
| Qwen3-8B FS-9 | 683 | 59.55% | 604 | 52.66% | Original notebook (`legacy-notebook`) |
| ACE-FinQA | 777 | 67.74% | 687 | 59.90% | Repository `strict-v1` |

The baseline values are verified against the original `ea_match` and `pa_match` flags in the retained run records. The ACE values are recomputed by executing its saved programs and comparing valid canonical programs. These rows use different evaluation protocols.

![Reported baseline and current ACE result](figures/test_results.svg)

## Difference of displayed rates

| Metric | Calculation | Difference |
|---|---|---:|
| Execution accuracy | 67.74 − 59.55 | +8.19 points |
| Program accuracy | 59.90 − 52.66 | +7.24 points |

These differences are calculated from the displayed two-decimal percentages. They are arithmetic comparisons across distinct evaluators, rather than paired estimates of model improvement. Raw count differences are not used to derive this displayed-rate table.

## Analysis using the same evaluator

The [strict-v1 diagnostic report](analysis/report.md) rescores both saved prediction sets with one evaluator. Its paired improvements, regressions, bootstrap intervals, McNemar tests and program-length breakdown describe that separate calculation. They do not describe the mixed-protocol table above and do not replace the original reported baseline.

Raw diagnostic counts are available in [`analysis/test_metrics.csv`](analysis/test_metrics.csv); the main table is exported to [`tables/test_results.csv`](tables/test_results.csv). The [manifest](manifest.json) labels the primary result as `mixed-protocol` and declares the evaluation profile for each method.

## Evidence retrieval from the report

This additional experiment retrieves supporting evidence without consulting `gold_inds`, gold programs, gold answers or the dataset's stored retriever scores. It ranks sentences and table rows **within the report supplied with each question**, using BM25 with `k1=1.2`, `b=0.75` and deterministic ties. It does not search across a collection of filings.

Column headers accompany table rows; the header itself is also a selectable evidence unit. Gold evidence IDs are read only after ranking to score retrieval. The fixed k values below are measured on both splits; no generator output or model training is involved.

| Split | k | Macro evidence recall | All facts recovered | Mean evidence characters | Character reduction |
|---|---:|---:|---:|---:|---:|
| dev | 1 | 43.08% | 30.12% | 150.25 | 96.44% |
| dev | 3 | 70.92% | 56.06% | 455.40 | 89.22% |
| dev | 5 | 82.36% | 70.78% | 755.69 | 82.12% |
| dev | 10 | 92.50% | 87.20% | 1518.32 | 64.07% |
| test | 1 | 44.34% | 32.00% | 156.96 | 96.24% |
| test | 3 | 69.85% | 55.45% | 470.54 | 88.72% |
| test | 5 | 80.70% | 69.40% | 777.21 | 81.37% |
| test | 10 | 90.16% | 82.82% | 1546.05 | 62.94% |

Macro evidence recall averages the fraction of annotated facts recovered for each question. “All facts recovered” requires every annotated fact for a question to appear in the selected units. Character reduction compares selected evidence text with all evidence units rendered by the same serializer; it does not estimate tokenizer counts, latency or monetary savings.

Top-5 retrieval recovers all annotated facts for 796/1,147 test questions and leaves at least one annotated fact unretrieved for 351 questions. Top-10 raises complete coverage to 950/1,147. This makes the evidence/length tradeoff measurable before a generator rerun. Complete coverage is neither necessary nor sufficient for answer correctness; **answer EA/PA under retrieved context has not been measured in this experiment**.

## Sources and run configuration

The original baseline and the current ACE result are recorded in `primary_result` in [`manifest.json`](manifest.json). The original thesis's ACE figures, 68.06% EA / 61.90% PA, remain in `thesis_reported` and the [Chapter 4 tables](../docs/thesis-results.md); the main table above uses ACE 67.74% EA / 59.90% PA.

The recorded historical ACE run used GPT-4o reflection, BF16 loading and an 8,192-token context. Current Colab defaults use GPT-4o mini, 4-bit loading and a 4,096-token context. Both configurations are recorded in the manifest.

## Reproduce

```bash
python scripts/check_consistency.py
python scripts/run_analysis.py --check
python scripts/export_historical_predictions.py --check  # full Git history
python scripts/audit_historical_results.py               # original baseline and source integrity
python scripts/generate_result_figures.py --check
```

For a new inference experiment, follow the [experiment guide](../docs/reproducibility.md).

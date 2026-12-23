# Experimental results

## Saved test predictions

Both methods are evaluated on the same **1,147 FinQA test questions** with annotated `gold_inds` evidence. The `strict-v1` evaluator executes every saved program again and recomputes both metrics; stored notebook correctness flags are ignored.

| Method | Correct execution | EA | Correct program | PA | Invalid programs |
|---|---:|---:|---:|---:|---:|
| Qwen3-8B FS-9 | 724 | 63.12% | 642 | 55.97% | 62 |
| ACE-FinQA | 777 | 67.74% | 687 | 59.90% | 81 |

EA compares executed answers after rounding to five decimal places. PA compares valid canonical programs, preserving operation order and references while normalizing numeric constants and commutative operands. These are repository `strict-v1` measurements; PA is not the symbolic equivalence metric used by the official FinQA leaderboard.

![Recomputed model comparison](figures/paired_comparison.svg)

## Paired gains and regressions

| Metric | Fixed baseline errors | Regressions | Gain (points) | 95% paired interval | Exact McNemar p |
|---|---:|---:|---:|---:|---:|
| Execution accuracy | 103 | 50 | +4.62 | [+2.53, +6.71] | 2.2e-05 |
| Program accuracy | 89 | 44 | +3.92 | [+1.92, +5.93] | 0.000119 |

Intervals use a paired percentile bootstrap with 10,000 resamples and seed 42. Each resample draws question pairs from the same saved runs. McNemar tests are two-sided exact binomial tests on discordant pairs. These statistics measure variation across questions conditional on these runs; they do not measure variation across training seeds or API model versions.

The net EA gain is 53 questions: **103 improvements minus 50 regressions**. Invalid programs rise from 62 to 81. Correct numerical answers with a structurally different program rise from 82 to 90; the saved test outputs therefore do not support a claim that ACE reduces such cases. These cases can include equivalent alternative programs as well as coincidental answers, because canonical PA does not prove full symbolic equivalence.

Every changed question, including regressions, is available in [`analysis/paired_changes.jsonl`](analysis/paired_changes.jsonl). The complete contingency tables and per-method counts are in [`analysis/paired_comparison.json`](analysis/paired_comparison.json).

## Program length on the test split

| Gold-program steps | Questions | Baseline EA | ACE EA | Baseline PA | ACE PA |
|---|---:|---:|---:|---:|---:|
| 1 | 654 | 63.76% | 70.34% | 57.95% | 63.91% |
| 2 | 409 | 66.50% | 68.95% | 60.88% | 62.10% |
| 3 | 55 | 54.55% | 54.55% | 16.36% | 18.18% |
| 4 | 10 | 30.00% | 30.00% | 30.00% | 30.00% |
| 5+ | 19 | 10.53% | 10.53% | 10.53% | 10.53% |

The observed EA improvement comes from the 1-step and 2-step groups. The saved outputs show **no EA improvement for 3+-step questions**. The 4-step and 5+-step groups contain only 10 and 19 questions respectively. The thesis's 883-example complexity table belongs to a different reporting record and is preserved in the [archive](../docs/thesis-results.md).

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

## Relation to the thesis

The [original thesis](../docs/thesis.pdf) reports 68.06% EA / 61.90% PA for ACE and 59.55% / 52.66% for the baseline. Those percentages are preserved as `thesis_reported` in [`manifest.json`](manifest.json), alongside the [Chapter 4 transcriptions](../docs/thesis-results.md). They are not mixed with the recomputed metrics above. No integer correct-answer count over 1,147 rounds to the reported ACE EA of 68.06%.

The thesis ablations and external FinQANet comparisons remain document references. Predictions for the seven ablation variants are not bundled, and external methods use their original evaluation protocols, so neither is used for the paired tests above.

The recorded historical ACE run used GPT-4o reflection, BF16 loading and an 8,192-token context. Current Colab defaults use GPT-4o mini, 4-bit loading and a 4,096-token context. Both configurations are recorded in the manifest. Running the current notebook produces a new experiment.

## Reproduce

```bash
python scripts/run_analysis.py --check
python scripts/export_historical_predictions.py --check  # full Git history
python scripts/audit_historical_results.py               # source artifact integrity
python scripts/generate_result_figures.py --check
```

For a new inference experiment, follow the [experiment guide](../docs/reproducibility.md).

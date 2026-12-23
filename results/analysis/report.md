# Same-evaluator diagnostics

The baseline scores on this page are recomputed diagnostics. The project retains **59.55% EA / 52.66% PA** as its original reported baseline in the [main results table](../report.md). Recomputing both methods with `strict-v1` is used here only for paired statistics.

## Saved test predictions

Both methods are evaluated on the same **1,147 FinQA test questions** with annotated `gold_inds` evidence. The `strict-v1` evaluator executes every saved program again and recomputes both metrics; stored notebook correctness flags are ignored.

| Method | Correct execution | EA | Correct program | PA | Invalid programs |
|---|---:|---:|---:|---:|---:|
| Qwen3-8B FS-9 | 724 | 63.12% | 642 | 55.97% | 62 |
| ACE-FinQA | 777 | 67.74% | 687 | 59.90% | 81 |

EA compares executed answers after rounding to five decimal places. PA compares valid canonical programs, preserving operation order and references while normalizing numeric constants and commutative operands. These are repository `strict-v1` measurements; PA is not the symbolic equivalence metric used by the official FinQA leaderboard.

![Recomputed model comparison](../figures/paired_comparison.svg)

## Paired gains and regressions

| Metric | Fixed baseline errors | Regressions | Gain (points) | 95% paired interval | Exact McNemar p |
|---|---:|---:|---:|---:|---:|
| Execution accuracy | 103 | 50 | +4.62 | [+2.53, +6.71] | 2.2e-05 |
| Program accuracy | 89 | 44 | +3.92 | [+1.92, +5.93] | 0.000119 |

Intervals use a paired percentile bootstrap with 10,000 resamples and seed 42. Each resample draws question pairs from the same saved runs. McNemar tests are two-sided exact binomial tests on discordant pairs. These statistics measure variation across questions conditional on these runs; they do not measure variation across training seeds or API model versions.

The net EA gain is 53 questions: **103 improvements minus 50 regressions**. Invalid programs rise from 62 to 81. Correct numerical answers with a structurally different program rise from 82 to 90; the saved test outputs therefore do not support a claim that ACE reduces such cases. These cases can include equivalent alternative programs as well as coincidental answers, because canonical PA does not prove full symbolic equivalence.

Every changed question, including regressions, is available in [`analysis/paired_changes.jsonl`](paired_changes.jsonl). The complete contingency tables and per-method counts are in [`analysis/paired_comparison.json`](paired_comparison.json).

## Program length on the test split

| Gold-program steps | Questions | Baseline EA | ACE EA | Baseline PA | ACE PA |
|---|---:|---:|---:|---:|---:|
| 1 | 654 | 63.76% | 70.34% | 57.95% | 63.91% |
| 2 | 409 | 66.50% | 68.95% | 60.88% | 62.10% |
| 3 | 55 | 54.55% | 54.55% | 16.36% | 18.18% |
| 4 | 10 | 30.00% | 30.00% | 30.00% | 30.00% |
| 5+ | 19 | 10.53% | 10.53% | 10.53% | 10.53% |

The observed EA improvement comes from the 1-step and 2-step groups. The saved outputs show **no EA improvement for 3+-step questions**. The 4-step and 5+-step groups contain only 10 and 19 questions respectively. The thesis's 883-example complexity table belongs to a different reporting record and is preserved in the [archive](../../docs/thesis-results.md).

# Strict-v1 diagnostics and retrieval analysis

The [diagnostic report](report.md) presents the paired calculation. Both prediction sets are rescored with `strict-v1` here; this does not replace the original baseline of **59.55% EA / 52.66% PA** in the [primary table](../report.md).

Run `python scripts/run_analysis.py --check` from the repository root. This uses the bundled dataset and saved predictions, without reading Git history or running a model.

| Artifact | Contents |
|---|---|
| [`test_metrics.csv`](test_metrics.csv) | Strict-v1 EA/PA counts, percentages, invalid programs and explicit metric-profile column |
| [`paired_comparison.json`](paired_comparison.json) | Per-method metrics, complexity buckets, paired bootstrap intervals and exact McNemar tests |
| [`paired_changes.jsonl`](paired_changes.jsonl) | Every question whose EA or PA changed, with programs, answers and dataset IDs |
| [`retrieval_benchmark.json`](retrieval_benchmark.json) | BM25 evidence recall and context size at k = 1, 3, 5, 10 on dev and test |

The bootstrap uses 10,000 resamples with seed 42 and the question pair as its unit. Its interval conditions on these two saved runs. Retrieval measurements use no generated answers. Definitions and interpretation are in the [report](../report.md).

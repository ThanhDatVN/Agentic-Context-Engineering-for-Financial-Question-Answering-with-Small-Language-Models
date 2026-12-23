# Result analysis

These files support the [published result record](../report.md).

| Artifact | Contents |
|---|---|
| [`evaluation.json`](evaluation.json) | Aggregate EA/PA counts and breakdowns by program length and operation |
| [`test_cases.jsonl`](test_cases.jsonl) | Each question's baseline and ACE programs and correctness outcomes |
| [`retrieval_benchmark.json`](retrieval_benchmark.json) | BM25 evidence recall and context size at k = 1, 3, 5, 10 |

Run `python scripts/run_analysis.py --check` from the repository root. It preserves the original baseline judgments, evaluates the saved ACE programs, and checks the resulting counts against the manifest.

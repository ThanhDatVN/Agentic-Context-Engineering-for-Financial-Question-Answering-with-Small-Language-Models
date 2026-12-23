# Result figures

The primary comparison is [`test_results.svg`](test_results.svg), rendered with Matplotlib from [`../manifest.json`](../manifest.json). It retains the original baseline and current ACE result and labels their different evaluators.

[`paired_comparison.svg`](paired_comparison.svg) is a separate same-evaluator diagnostic chart, rendered from [`../analysis/paired_comparison.json`](../analysis/paired_comparison.json).

The three archived charts below are generated from the Chapter 4 CSV tables in [`../tables/`](../tables/). Their captions identify the thesis reporting protocol.

- [`model_comparison.svg`](model_comparison.svg) — Table 4.4 in thesis order;
- [`complexity_gain.svg`](complexity_gain.svg) — Table 4.5 on the FinQA dev split;
- [`ablation_effects.svg`](ablation_effects.svg) — Table 4.7 deltas from full ACE-FinQA.

Regenerate and verify them with:

```bash
python scripts/generate_result_figures.py
python scripts/generate_result_figures.py --check
```

Notebook-created figures are run diagnostics and are not part of the published record.

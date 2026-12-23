# Result figures

The primary comparison is [`paired_comparison.svg`](paired_comparison.svg), rendered with Matplotlib from [`../analysis/paired_comparison.json`](../analysis/paired_comparison.json).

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

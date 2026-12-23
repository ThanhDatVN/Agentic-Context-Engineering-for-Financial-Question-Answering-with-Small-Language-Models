# Experiment notebooks

| Notebook | Experiment |
|---|---|
| [`01_qwen3_baseline.ipynb`](01_qwen3_baseline.ipynb) | Qwen3-8B baseline with FS-9 prompts and annotated evidence |
| [`02_ace_finqa.ipynb`](02_ace_finqa.ipynb) | ACE playbook training, checkpoint selection and frozen-playbook evaluation |

Use a fresh Colab runtime for each notebook and run cells in order. Set dataset/output paths before configuration and store the Reflector API key in Colab Secrets. The [experiment guide](../docs/reproducibility.md#train-the-ace-playbook-in-colab) explains the full sequence.

Current defaults and retained historical settings differ; both are recorded in [`results/manifest.json`](../results/manifest.json). Score saved predictions with `ace-finqa evaluate`; inline notebook metrics are diagnostics. The reproducible saved-run comparison is in the [results report](../results/report.md).

For a new context-mode experiment without playbook training, use `prepare-prompts` and `scripts/generate_predictions.py` as described in the guide. That path uses `core-zero-shot-v1`, independently of FS-9.

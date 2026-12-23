# Contributing

Install the development environment with `uv sync --locked --extra dev` or `python -m pip install -e ".[dev]"`. Run the validation commands in the [experiment guide](docs/reproducibility.md#validate-a-change) before opening a pull request.

## Code and notebooks

Reusable data, retrieval, execution and evaluation logic belongs under `src/ace_finqa/`. Keep the CPU package independent of CUDA, model downloads and API credentials. Add tests for changes to metric semantics, execution, data alignment or retrieval. Strip notebook outputs and widget state before committing.

## Experiments and results

Save new runs under `outputs/`. Include raw predictions, dataset and prompt hashes, model revisions, decoding settings, seeds, package versions and the selected playbook. Name the context mode explicitly and freeze training/dev choices before test evaluation.

Recompute new comparisons using the same evaluator for both methods. Report counts, gains, regressions and uncertainty alongside percentages. Keep thesis transcriptions labeled as source-document values. Update the report, manifest and generated analysis together when publishing a result.

The project code is distributed under the [MIT License](LICENSE). Preserve upstream attribution for FinQA and other third-party material; see [third-party notices](THIRD_PARTY_NOTICES.md). The thesis PDF is excluded from the code license.

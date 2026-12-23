# Running and reproducing experiments

## Install the CPU package

Use Python 3.10 or newer. The runtime package has no third-party dependencies.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

For the exact development dependency versions used in CI, run `uv sync --locked --extra dev` instead. No model weights or API calls are used by CPU analysis.

## Verify reported results and reproduce diagnostics

```bash
python scripts/run_analysis.py --check
python scripts/generate_result_figures.py --check
python scripts/check_consistency.py
ace-finqa verify-repo --data-dir data/finqa --results-dir results
```

`run_analysis.py` exports the declared main table to `results/tables/test_results.csv` and independently reads the bundled dev/test data and saved test programs. It recomputes strict-v1 diagnostic EA/PA, complexity buckets, paired gains and regressions, bootstrap intervals, exact McNemar tests, and report-local BM25 retrieval metrics. Omit `--check` to regenerate the analysis files. It runs from a shallow clone or source archive.

To verify the connection to original run artifacts, use a full clone and run:

```bash
git fetch --unshallow  # only for a shallow clone
python scripts/export_historical_predictions.py --check
python scripts/audit_historical_results.py
```

The original baseline remains 59.55% EA / 52.66% PA; ACE remains 67.74% EA / 59.90% PA under strict-v1. The main table labels their different evaluation protocols. The strict-v1 CLI rescores predictions for diagnostics and does not redefine the reported baseline.

Export validation checks original blob hashes, dataset indices, source questions and gold programs. The retained historical metadata and the current notebook defaults are both recorded in [`results/manifest.json`](../results/manifest.json).

## Evaluate your own predictions

JSON, JSONL and CSV prediction files are accepted. Use an explicit dataset index and sample ID:

```json
{"index": 0, "sample_id": "ETR/2016/page_23.pdf-2", "program": "subtract(5829, 5735)"}
```

`program`, `pred_prog` and `predicted_program` provide a program directly. `output`, `pred_text` and `response` provide raw generated text for extraction. Missing programs count as incorrect. Duplicate indices, out-of-range indices, mismatched sample IDs and incomplete coverage are rejected. For deliberate partial analysis, `evaluate --allow-partial` reports coverage explicitly.

```bash
ace-finqa evaluate --data-file data/finqa/test.json --predictions outputs/predictions.jsonl --include-details --output outputs/evaluation.json --pretty
ace-finqa compare --data-file data/finqa/test.json --baseline results/predictions/qwen3_baseline.jsonl --candidate outputs/predictions.jsonl --output outputs/comparison.json --pretty
```

Paired comparison requires complete predictions for the same questions. Both methods are rescored with `strict-v1`; stored EA/PA flags are ignored.

## Run inference with report-local retrieval

The exported prompt format supports three context modes: `oracle` uses annotated evidence, `full` includes the supplied report excerpt, and `retrieved` uses BM25 top-k evidence. These modes share the `core-zero-shot-v1` prompt, which is a new inference protocol distinct from the notebooks' FS-9 protocol.

```bash
ace-finqa retrieve --data-file data/finqa/dev.json --index 0 --top-k 5 --pretty
ace-finqa benchmark-retrieval --data-file data/finqa/dev.json --output outputs/dev-retrieval.json --pretty
ace-finqa prepare-prompts --data-file data/finqa/dev.json --context-mode retrieved --top-k 5 --output outputs/dev-prompts.json
```

For a frozen playbook experiment, add `--playbook playbooks/finqa_qwen3_8b.txt` to `prepare-prompts`, or supply a newly trained playbook. Train and select a new playbook before test evaluation. The exported file records its SHA-256, the dataset hash and the context mode. It contains chat messages and sample identities, with no target answers or programs in the model input.

On Linux/CUDA with vLLM installed, generate predictions using an immutable model revision:

```bash
python scripts/generate_predictions.py --prompts outputs/dev-prompts.json --model Qwen/Qwen3-8B --revision MODEL_COMMIT_SHA --output outputs/dev-predictions.jsonl
ace-finqa evaluate --data-file data/finqa/dev.json --predictions outputs/dev-predictions.jsonl --output outputs/dev-evaluation.json --pretty
```

Replace `MODEL_COMMIT_SHA` with the 40-character commit from the model repository's revision history. The runner pins model and tokenizer revisions, disables Qwen3 thinking, uses temperature 0 and seed 42, rejects prompts exceeding the configured context length, and refuses to overwrite existing output. A companion `.meta.json` records hashes, settings, timestamps, code revision and length-stopped outputs. See the [Qwen3 model card](https://huggingface.co/Qwen/Qwen3-8B) and [vLLM offline interface](https://docs.vllm.ai/en/stable/api/vllm/entrypoints/llm/).

Use the same model revision, precision, prompt, seed and decoding settings when comparing no-playbook and frozen-playbook conditions. Select k and checkpoints on dev, then evaluate the frozen configuration on test. Context length, latency and answer accuracy must be measured from that run; the CPU retrieval benchmark does not establish them.

## Train the ACE playbook in Colab

The notebooks use Linux/CUDA, Google Drive, external model downloads and the bootstrap cells documented in [`requirements/experiment.txt`](../requirements/experiment.txt). ACE training reads `OPENAI_API_KEY` from Colab Secrets. The package does not automatically load `.env`; [`.env.example`](../.env.example) lists the available environment variables.

1. Open [`01_qwen3_baseline.ipynb`](../notebooks/01_qwen3_baseline.ipynb) in a fresh runtime for baseline inference.
2. Set `ACE_FINQA_DRIVE_BASE`, `ACE_FINQA_DATA_DIR`, `ACE_FINQA_OUTPUT_DIR` and `ACE_FINQA_EVAL_SPLIT` before configuration.
3. Open [`02_ace_finqa.ipynb`](../notebooks/02_ace_finqa.ipynb) in another fresh runtime for playbook training.
4. Use a new run name and output directory; run cells in order. Resume only an interrupted run using its own checkpoint.
5. Preserve predictions, selected playbook, package versions, model revisions, seeds, prompts and run metadata. Score final outputs with the CLI.

The current defaults use Qwen3-8B in 4-bit NF4, a 4,096-token context, FS-9 prompting, GPT-4o mini reflection, one pass over a target of 600 training examples, and three verification rounds requiring EA and PA. The retained ACE run used BF16, 8,192 tokens, GPT-4o, a realized 594-example subset, two completed epochs and up to five verification rounds with `verify_require_pa=false`. Current notebooks therefore define a new run configuration.

## Validate a change

```bash
ruff check src tests scripts
ruff format --check src tests scripts
python -m unittest discover -s tests -v
python scripts/refactor_notebooks.py --check notebooks/01_qwen3_baseline.ipynb notebooks/02_ace_finqa.ipynb
python scripts/prepare_notebooks.py --check notebooks/01_qwen3_baseline.ipynb notebooks/02_ace_finqa.ipynb
python scripts/check_consistency.py
python scripts/export_historical_predictions.py --check
python scripts/audit_historical_results.py
python scripts/run_analysis.py --check
python scripts/generate_result_figures.py --check
ace-finqa verify-repo --data-dir data/finqa --results-dir results
```

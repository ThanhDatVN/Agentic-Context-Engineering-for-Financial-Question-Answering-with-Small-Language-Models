# ACE-FinQA

**Adaptive reasoning playbooks for financial question answering with Qwen3-8B.**

[![CI](https://github.com/ThanhDatVN/Agentic-Context-Engineering-for-Financial-Question-Answering-with-Small-Language-Models/actions/workflows/ci.yml/badge.svg)](https://github.com/ThanhDatVN/Agentic-Context-Engineering-for-Financial-Question-Answering-with-Small-Language-Models/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-16a34a.svg)](LICENSE)

[Method](docs/methodology.md) · [Results](results/report.md) · [Run experiments](docs/reproducibility.md) · [Thesis](docs/thesis.pdf)

ACE-FinQA builds a small, readable playbook of financial reasoning strategies instead of fine-tuning model weights. Qwen3-8B generates executable FinQA programs; a training-time Reflector proposes strategies; a deterministic Curator verifies and maintains them. Final answer generation uses the local model and frozen playbook.

The repository includes experiment notebooks, saved test predictions, an arithmetic DSL executor, paired statistical analysis, and a report-local evidence retriever. Developed by **Lê Thành Đạt** at the University of Engineering and Technology, Vietnam National University, Hanoi.

## Test results

**1,147 FinQA test questions**, with annotated evidence (`gold_inds`). The baseline retains its original notebook evaluation; ACE uses the repository's `strict-v1` evaluator.

| Method | Execution accuracy | Program accuracy | Evaluation |
|---|---:|---:|---|
| Qwen3-8B FS-9 | 59.55% (683/1,147) | 52.66% (604/1,147) | Original notebook |
| **ACE-FinQA** | **67.74% (777/1,147)** | **59.90% (687/1,147)** | `strict-v1` |
| Difference of displayed rates | +8.19 points | +7.24 points | Different evaluators |

The rows use different evaluation protocols. The differences above are arithmetic on the displayed percentages, rather than a paired estimate of improvement. [Result sources](results/report.md) and [a separate same-evaluator analysis](results/analysis/report.md) document both records.

![Original baseline and current ACE result, with evaluation protocols labeled](results/figures/test_results.svg)

A separate **BM25 evidence-retrieval experiment** measures the step before reasoning: top-5 retrieval recovers all annotated facts for **69.40%** of test questions while reducing evidence characters by **81.37%**. These are retrieval measurements; answer accuracy with retrieved context requires a new inference run. The [original thesis tables](docs/thesis-results.md) are preserved separately.

## Try it

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"

# Reproduce the saved-run comparison and retrieval benchmark.
python scripts/run_analysis.py --check
```

Retrieve evidence for a question from a FinQA report:

```bash
ace-finqa retrieve --data-file data/finqa/test.json --index 0 --top-k 5 --pretty
```

Score the saved predictions or export inputs for a new inference run:

```bash
ace-finqa prepare-prompts --data-file data/finqa/dev.json --context-mode retrieved --top-k 5 --output outputs/dev-prompts.json
ace-finqa evaluate --data-file data/finqa/test.json --predictions results/predictions/ace_finqa.jsonl --pretty
```

The [experiment guide](docs/reproducibility.md) connects these steps to local vLLM inference and explains the Colab notebooks. CPU analysis needs no model download or API key. `ace-finqa --help` lists all commands.

## How it works

```mermaid
flowchart LR
    Q[Question + evidence] --> G[Qwen3-8B Generator]
    P[Reasoning playbook] --> G
    G --> X[DSL execution]
    X --> A[Answer + execution trace]
    X --> R[Training-time Reflector]
    R --> V[Static + behavioral verification]
    V --> C[Deterministic Curator]
    C --> P
```

Training uses the FinQA training split to construct the playbook and development data to select checkpoints. The playbook is frozen for test inference. Programs make operands, operation order, intermediate values, and execution failures inspectable. [Read the method →](docs/methodology.md)

## Repository map

| Path | Contents |
|---|---|
| [`src/ace_finqa/`](src/ace_finqa/) | Data loading, prompts, BM25 retrieval, DSL execution, evaluation, paired comparison, CLI |
| [`notebooks/`](notebooks/) | Baseline inference and ACE playbook training in Colab |
| [`playbooks/`](playbooks/) | The frozen three-bullet playbook from the historical experiment |
| [`data/`](data/) | FinQA train/dev/test snapshots and provenance |
| [`results/predictions/`](results/predictions/) | Aligned baseline and ACE test programs |
| [`results/analysis/`](results/analysis/) | Recomputed metrics, paired changes, retrieval measurements |
| [`results/tables/`](results/tables/) | Original Chapter 4 table transcriptions |
| [`docs/`](docs/) | Method, experiment guide, thesis and archived tables |
| [`scripts/`](scripts/) | Inference, analysis, provenance checks and figure generation |
| [`tests/`](tests/) | CPU tests for parsing, execution, evaluation, comparison and retrieval |

## Development

```bash
ruff check src tests scripts
ruff format --check src tests scripts
python -m unittest discover -s tests -v
python scripts/check_consistency.py
python scripts/run_analysis.py --check
```

See [Contributing](CONTRIBUTING.md) for the complete checks and experiment conventions.

## Citation and license

Use [`CITATION.cff`](CITATION.cff) to cite this project. The [FinQA dataset](https://github.com/czyssrs/FinQA) and external materials retain their upstream attribution; see [data provenance](data/README.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

Code is released under the [MIT License](LICENSE). The [thesis PDF](docs/thesis.pdf) is the author's academic work and is excluded from that code license.

# Scripts

Run these from the repository root after installing the package.

| Script | Purpose |
|---|---|
| `run_analysis.py [--check]` | Reproduce published metrics, subgroup tables and retrieval measurements |
| `generate_predictions.py --help` | Run exported chat prompts with a revision-pinned local vLLM model |
| `export_historical_predictions.py [--check]` | Recover aligned programs from original Git blobs; requires full history |
| `audit_historical_results.py` | Verify original blob hashes, counts and recorded run settings |
| `check_consistency.py` | Check primary metrics, exported hashes, thesis tables, links and notebook configuration |
| `generate_result_figures.py [--check]` | Generate result SVGs from the recorded data |
| `prepare_notebooks.py [--check] NOTEBOOK...` | Strip outputs, execution state and widgets |
| `refactor_notebooks.py [--check] NOTEBOOK...` | Maintain notebook sectioning and canonical configuration |

CPU analysis is deterministic and makes no model or API calls. The inference runner imports vLLM only when explicitly executed. See [the experiment guide](../docs/reproducibility.md) for commands in context.

# Methodology

## Task

ACE-FinQA asks whether Agentic Context Engineering can improve a small language model on multi-step financial program synthesis without fine-tuning model weights. Each FinQA answer is represented as a flat executable program over arithmetic and table aggregation operations.

The thesis experiment is a controlled reasoning study: prompts use supporting facts from the dataset's annotated `qa.gold_inds`. Retrieval quality is therefore held outside the measured pipeline. Results must be labeled **oracle-context**, not end-to-end financial QA.

## System roles

### Generator

Qwen3-8B receives the question, oracle context, system rules, nine few-shot examples, and selected playbook bullets. It emits a flat FinQA DSL program. Final evaluation uses deterministic, single-shot generation at temperature 0 with seed 42.

### Reflector

When a training example fails, the Reflector analyzes the question, predicted program, execution result, gold program, diagnosis, and relevant playbook context. It proposes a general strategy bullet rather than a sample-specific solution.

The retained historical run records `gpt-4o` as the training-time Reflector; the cleaned rerun notebook defaults to GPT-4o mini at temperature 0 with JSON response mode. Both profiles are recorded in `results/manifest.json`. Final inference does not use the API.

### Curator

The Curator is rule-based Python. It validates, inserts, tracks, promotes, demotes, and prunes bullets. Its purpose is to keep the playbook auditable and to prevent unconstrained LLM-written memory from directly controlling later generations.

## Training loop

```mermaid
sequenceDiagram
    participant D as FinQA train sample
    participant G as Generator
    participant X as DSL evaluator
    participant R as Reflector
    participant Q as Quality Gate
    participant C as Curator
    participant P as Playbook

    D->>G: question + oracle context + retrieved bullets
    G->>X: predicted DSL program
    X-->>G: EA/PA outcome and diagnosis
    alt failure eligible for reflection
        X->>R: trace + diagnosis + cluster scaffold
        R->>Q: proposed general bullet
        Q->>G: behavioral verification attempts
        Q->>C: accepted candidate
        C->>P: insert/update, track lift and tier
    end
```

## Research mechanisms

### Reasoning-aware outcomes

The notebook distinguishes correct, lucky-guess, execution-mismatch, wrong-reasoning, and no-program outcomes. Checkpoint selection combines EA and PA using a reported `0.6 × EA + 0.4 × PA` score and a PA guard intended to prevent EA gains caused by structurally wrong programs.

### Defense in depth

The cleaned rerun notebook sends candidate bullets through six static Quality Gate layers and at most three Verify-Iterate rounds, requiring both EA and PA. The historical metadata records at most five rounds and `verify_require_pa=false`. The notebook contains layered checks for syntax, FinQA conventions, specificity, duplicate content, and observed Generator behavior, but the cleaned defaults must not be presented as the exact historical run configuration.

### Cluster-aware memory

Questions are assigned to hand-designed structural clusters. Retrieval separates stable Tier 1 bullets from dynamic Tier 2 bullets and combines semantic, lexical, value, and usage signals. Dev-set leave-one-out measurements estimate a bullet's contribution; an exponential moving average tracks the observed dev-score difference. This is an empirical ablation signal, not a causal estimate from randomized trials.

### Selection and pruning

The experiment tracks multiple best snapshots (composite, EA-constrained, and PA). It also contains automatic ablation and post-training pruning logic. The thesis selects a three-bullet playbook and reports seven ablations; their aggregate values are preserved in `results/tables/`.

## Evaluation semantics

The main table retains the original notebook baseline (59.55% EA / 52.66% PA) and the current strict-v1 ACE result (67.74% EA / 59.90% PA), with a declared evaluator for each row. The original baseline is checked against stored notebook flags. Same-evaluator recomputation is a separate diagnostic analysis under `results/analysis/`; its paired tests do not apply to the mixed-protocol main table. Both cleaned notebooks use fail-closed FinQA execution, exact table-row lookup, percent-literal conversion, and answer comparison after rounding to five decimal places.

The CPU package provides the `strict-v1` fail-closed evaluator for development and regression testing. It converts percent literals to decimals, resolves FinQA table row labels, rejects invalid references, and returns structured errors for malformed programs. Its output must be labeled `strict-v1` and must not be represented as an official FinQA leaderboard result.

## Evidence retrieval experiment

The reusable package implements report-local BM25 over pre-text sentences, post-text sentences, a table-header unit and table rows with column headers. It reads the question and source report only. Gold evidence IDs and precomputed retriever scores do not enter ranking. Fixed top-k values of 1, 3, 5 and 10 are evaluated against annotated evidence afterward.

The `oracle`, `full` and `retrieved` prompt modes support a controlled context experiment. The `core-zero-shot-v1` exporter uses one common system/output template and an optional frozen playbook; it does not reproduce the historical FS-9 prompt. Train a playbook on train, select it on dev and freeze it before exporting test prompts.

## Saved-run comparison

Both saved test prediction sets are rescored with `strict-v1` and aligned by dataset index and ID. The analysis records improvements and regressions, recomputes all program-length buckets, estimates a paired percentile-bootstrap confidence interval with 10,000 question resamples, and applies a two-sided exact McNemar test to discordant correctness pairs. These tests condition on the saved runs.

The [diagnostic report](../results/analysis/report.md) contains the recomputed measurements; the [main report](../results/report.md) retains the original baseline. The [thesis archive](thesis-results.md) preserves document-reported values and ablations with their original reporting protocol.

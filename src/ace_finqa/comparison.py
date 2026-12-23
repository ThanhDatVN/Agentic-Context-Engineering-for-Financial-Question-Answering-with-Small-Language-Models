"""Paired comparison of predictions scored by the same evaluator."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

from .evaluation import EvaluationError, EvaluationReport


def paired_accuracy(
    baseline: Sequence[bool],
    candidate: Sequence[bool],
    *,
    resamples: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """Exact two-sided McNemar test and paired percentile bootstrap interval.

    Bootstrap draws sample the empirical {-1, 0, +1} correctness differences.
    This is equivalent to resampling aligned question pairs with replacement.
    The interval describes question sampling, not variation across model seeds.
    """
    if not baseline or len(baseline) != len(candidate):
        raise EvaluationError("Comparison requires non-empty, equally sized paired results")
    if resamples < 100:
        raise EvaluationError("Use at least 100 bootstrap resamples")
    if any(type(value) is not bool for value in (*baseline, *candidate)):
        raise EvaluationError("Paired correctness values must be booleans")
    total = len(baseline)
    improved = sum(not left and right for left, right in zip(baseline, candidate, strict=True))
    regressed = sum(left and not right for left, right in zip(baseline, candidate, strict=True))
    both_correct = sum(left and right for left, right in zip(baseline, candidate, strict=True))
    discordant = improved + regressed
    p_value = (
        min(
            1.0,
            2
            * sum(math.comb(discordant, k) for k in range(min(improved, regressed) + 1))
            / 2**discordant,
        )
        if discordant
        else 1.0
    )
    rng = random.Random(seed)
    if discordant:
        draws = sorted(
            100
            * sum(
                rng.choices((-1, 0, 1), weights=(regressed, total - discordant, improved), k=total)
            )
            / total
            for _ in range(resamples)
        )
        interval = [draws[int((resamples - 1) * q)] for q in (0.025, 0.975)]
    else:
        interval = [0.0, 0.0]
    return {
        "total": total,
        "baseline_correct": sum(baseline),
        "candidate_correct": sum(candidate),
        "both_correct": both_correct,
        "both_wrong": total - both_correct - discordant,
        "improved": improved,
        "regressed": regressed,
        "delta_points": round(100 * (improved - regressed) / total, 6),
        "bootstrap_95_ci_points": [round(value, 6) for value in interval],
        "mcnemar_exact_two_sided_p": p_value,
    }


def compare_reports(
    baseline: EvaluationReport,
    candidate: EvaluationReport,
    *,
    resamples: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """Require complete, identical datasets and aligned question identities."""
    if baseline.coverage != 1 or candidate.coverage != 1:
        raise EvaluationError("Paired comparison requires complete prediction coverage")
    if baseline.dataset_sha256 != candidate.dataset_sha256:
        raise EvaluationError("Paired reports refer to different datasets")
    left = baseline.details
    right = candidate.details
    if not left or len(left) != len(right):
        raise EvaluationError("Paired comparison requires equally sized per-question results")
    for before, after in zip(left, right, strict=True):
        identity = (
            before.index,
            before.sample_id,
            before.question,
            before.gold_program,
            before.gold_answer,
        )
        other = (
            after.index,
            after.sample_id,
            after.question,
            after.gold_program,
            after.gold_answer,
        )
        if identity != other:
            raise EvaluationError(f"Question alignment mismatch at index {before.index}")
    paired = {
        metric: paired_accuracy(
            [getattr(row, metric) for row in left],
            [getattr(row, metric) for row in right],
            resamples=resamples,
            seed=seed,
        )
        for metric in ("execution_accuracy", "program_accuracy")
    }
    return {
        "schema": "ace-finqa.paired-comparison.v1",
        "metric_profile": "strict-v1",
        "dataset": baseline.to_dict()["dataset"],
        "bootstrap": {
            "resamples": resamples,
            "seed": seed,
            "unit": "question pair",
            "interval": "95% percentile; conditional on these two saved runs",
        },
        "baseline": baseline.to_dict(),
        "candidate": candidate.to_dict(),
        "paired": paired,
    }

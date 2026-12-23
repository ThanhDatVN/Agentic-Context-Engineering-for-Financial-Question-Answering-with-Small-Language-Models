"""Deterministic report-local BM25 evidence retrieval without gold annotations."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .prompting import ContextBuildError

_TOKEN = re.compile(r"[a-z]+|\d+(?:\.\d+)?")
_STOPWORDS = frozenset(
    (
        "a an and are as at be by for from how in is it of on or that the to was were "
        "what which with"
    ).split()
)


def tokenize(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text.casefold()) if token not in _STOPWORDS]


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    text: str
    score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evidence_units(sample: Mapping[str, Any]) -> list[Evidence]:
    """Use report sentences and table rows; ignore qa and stored rankings.

    FinQA text_N indices span pre_text followed by post_text. Table rows retain
    their original row index. Column headers are attached to each row.
    """
    units = [
        Evidence(f"text_{i}", str(text).strip())
        for i, text in enumerate([*sample.get("pre_text", []), *sample.get("post_text", [])])
        if str(text).strip()
    ]
    table = sample.get("table", [])
    if table:
        headers = table[0]
        units.append(Evidence("table_0", "Table headers | " + " | ".join(map(str, headers))))
        for i, row in enumerate(table[1:], 1):
            if not row:
                continue
            values = [
                f"{headers[j] if j < len(headers) else f'column {j}'}: {cell}"
                for j, cell in enumerate(row[1:], 1)
            ]
            units.append(Evidence(f"table_{i}", f"{row[0]} | " + " | ".join(values)))
    return units


def retrieve(
    sample: Mapping[str, Any],
    question: str,
    *,
    top_k: int = 5,
    k1: float = 1.2,
    b: float = 0.75,
) -> list[Evidence]:
    """Rank within the supplied report; ties preserve report order."""
    if top_k < 1:
        raise ContextBuildError("top_k must be a positive integer")
    if not math.isfinite(k1) or k1 <= 0 or not math.isfinite(b) or not 0 <= b <= 1:
        raise ContextBuildError("BM25 requires finite k1 > 0 and 0 <= b <= 1")
    units = evidence_units(sample)
    if not units:
        raise ContextBuildError("Sample has no report evidence to retrieve")
    terms = set(tokenize(question))
    documents = [Counter(tokenize(unit.text)) for unit in units]
    lengths = [sum(document.values()) for document in documents]
    average_length = sum(lengths) / len(lengths) or 1.0
    frequency = Counter(term for document in documents for term in document)
    scored = []
    for unit, document, length in zip(units, documents, lengths, strict=True):
        score = 0.0
        for term in sorted(terms):
            count = document[term]
            if count:
                idf = math.log(1 + (len(units) - frequency[term] + 0.5) / (frequency[term] + 0.5))
                score += (
                    idf * count * (k1 + 1) / (count + k1 * (1 - b + b * length / average_length))
                )
        scored.append(Evidence(unit.evidence_id, unit.text, round(score, 10)))
    return sorted(scored, key=lambda unit: -unit.score)[:top_k]


def benchmark_retrieval(
    samples: Sequence[Mapping[str, Any]],
    *,
    top_ks: Sequence[int] = (1, 3, 5, 10),
) -> dict[str, Any]:
    """Gold IDs are read only after ranking, to measure evidence recall."""
    ks = sorted(set(top_ks))
    if not samples or not ks or any(k < 1 for k in ks):
        raise ContextBuildError("Benchmark requires samples and positive top-k values")
    accum = {k: {"recall": 0.0, "hits": 0, "complete": 0, "chars": 0} for k in ks}
    full_chars = 0
    for sample in samples:
        ranked = retrieve(sample, sample["qa"]["question"], top_k=max(ks))
        gold = set(sample["qa"].get("gold_inds", {}))
        available = {unit.evidence_id for unit in evidence_units(sample)}
        if not gold or not gold <= available:
            raise ContextBuildError(
                f"Missing or unmapped gold evidence: {sorted(gold - available)}"
            )
        full_chars += sum(len(unit.text) for unit in evidence_units(sample))
        for k in ks:
            selected = ranked[:k]
            found = len({unit.evidence_id for unit in selected} & gold)
            accum[k]["recall"] += found / len(gold)
            accum[k]["hits"] += found > 0
            accum[k]["complete"] += found == len(gold)
            accum[k]["chars"] += sum(len(unit.text) for unit in selected)
    count = len(samples)
    return {
        "schema": "ace-finqa.retrieval-benchmark.v1",
        "method": "report-local BM25",
        "k1": 1.2,
        "b": 0.75,
        "records": count,
        "mean_full_evidence_chars": round(full_chars / count, 2),
        "by_top_k": {
            str(k): {
                "macro_evidence_recall_pct": round(100 * values["recall"] / count, 2),
                "any_evidence_hit_pct": round(100 * values["hits"] / count, 2),
                "all_evidence_recovered_pct": round(100 * values["complete"] / count, 2),
                "all_evidence_recovered_count": values["complete"],
                "mean_selected_chars": round(values["chars"] / count, 2),
                "evidence_char_reduction_pct": round(100 * (1 - values["chars"] / full_chars), 2)
                if full_chars
                else 0.0,
            }
            for k, values in accum.items()
        },
    }

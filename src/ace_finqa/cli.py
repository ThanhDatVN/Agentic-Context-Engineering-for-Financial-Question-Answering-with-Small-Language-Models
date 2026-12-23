"""Command-line interface for the dependency-free ACE-FinQA core."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .artifacts import verify_repository
from .comparison import compare_reports
from .data import DatasetError, load_split, sha256_file, summarize_data_dir
from .evaluation import EvaluationError, evaluate_files
from .prompting import DEFAULT_SYSTEM_PROMPT, ContextMode, PromptSpec, build_messages
from .retrieval import benchmark_retrieval, retrieve


def _add_pretty_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Indent JSON output for people instead of emitting compact JSON.",
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the public argparse tree (also useful for documentation tests)."""

    parser = argparse.ArgumentParser(
        prog="ace-finqa",
        description="CPU-safe FinQA data, evaluation, and artifact tools.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    data_summary = commands.add_parser(
        "data-summary",
        help="Validate and summarize canonical train/dev/test splits.",
    )
    data_summary.add_argument(
        "data_dir",
        nargs="?",
        default=None,
        help="Directory containing train.json, dev.json, and test.json.",
    )
    data_summary.add_argument(
        "--data-dir",
        dest="data_dir_option",
        help="Explicit alias for the optional data directory argument.",
    )
    data_summary.add_argument(
        "--no-enforce-size",
        action="store_true",
        help="Allow fixture-sized splits instead of requiring canonical FinQA counts.",
    )
    _add_pretty_option(data_summary)

    evaluate = commands.add_parser(
        "evaluate",
        help="Recompute strict-v1 EA/PA metrics from model predictions.",
    )
    evaluate.add_argument(
        "dataset",
        nargs="?",
        help="FinQA split JSON. May also be supplied with --data.",
    )
    evaluate.add_argument(
        "--data",
        "--data-file",
        dest="data_option",
        help="FinQA split JSON (explicit alias for the optional positional argument).",
    )
    evaluate.add_argument(
        "--predictions",
        required=True,
        help="Prediction records in JSON, JSONL, or CSV format.",
    )
    evaluate.add_argument(
        "--allow-partial",
        action="store_true",
        help="Evaluate an explicitly partial index set and report coverage.",
    )
    evaluate.add_argument(
        "--include-details",
        action="store_true",
        help="Include per-record programs, values, errors, and outcomes.",
    )
    evaluate.add_argument(
        "--output",
        help="Write the JSON report atomically to this path as well as stdout.",
    )
    _add_pretty_option(evaluate)

    compare = commands.add_parser("compare", help="Paired strict-v1 comparison and uncertainty.")
    compare.add_argument("--data-file", required=True)
    compare.add_argument("--baseline", required=True)
    compare.add_argument("--candidate", required=True)
    compare.add_argument("--resamples", type=int, default=10000)
    compare.add_argument("--seed", type=int, default=42)
    compare.add_argument("--output")
    _add_pretty_option(compare)

    retrieval = commands.add_parser(
        "retrieve", help="Retrieve report evidence without gold labels."
    )
    retrieval.add_argument("--data-file", required=True)
    retrieval.add_argument("--index", type=int, default=0)
    retrieval.add_argument("--question", help="Override the question for this report.")
    retrieval.add_argument("--top-k", type=int, default=5)
    _add_pretty_option(retrieval)

    benchmark = commands.add_parser("benchmark-retrieval", help="Measure evidence recall at k.")
    benchmark.add_argument("--data-file", required=True)
    benchmark.add_argument("--top-k", type=int, nargs="+", default=[1, 3, 5, 10])
    benchmark.add_argument("--output")
    _add_pretty_option(benchmark)

    prompts = commands.add_parser("prepare-prompts", help="Export chat messages for inference.")
    prompts.add_argument("--data-file", required=True)
    prompts.add_argument("--context-mode", choices=[m.value for m in ContextMode], required=True)
    prompts.add_argument("--top-k", type=int, default=5)
    prompts.add_argument("--playbook", help="Optional frozen playbook text file.")
    prompts.add_argument("--output", required=True)
    _add_pretty_option(prompts)

    verify = commands.add_parser(
        "verify-repo",
        help="Validate data and cross-check structured result artifacts.",
    )
    verify.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Repository root (defaults to the current directory).",
    )
    verify.add_argument(
        "--data-dir",
        help="Dataset directory, resolved relative to root unless absolute.",
    )
    verify.add_argument(
        "--results-dir",
        help="Result artifact directory, resolved relative to root unless absolute.",
    )
    _add_pretty_option(verify)
    return parser


def _encode(payload: Any, *, pretty: bool) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        indent=2 if pretty else None,
        separators=None if pretty else (",", ":"),
        sort_keys=True,
    )


def _write_atomic(path: str | Path, content: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp")
    try:
        temporary.write_text(content + "\n", encoding="utf-8")
        temporary.replace(target)
    finally:
        if temporary.exists():
            temporary.unlink()


def _dataset_argument(args: argparse.Namespace) -> str:
    positional = args.dataset
    option = args.data_option
    if positional and option and Path(positional) != Path(option):
        raise EvaluationError(
            "Dataset was supplied twice with different values; use either the positional "
            "argument or --data."
        )
    value = option or positional
    if not value:
        raise EvaluationError("evaluate requires a dataset path (positional or --data)")
    return str(value)


def _data_directory_argument(args: argparse.Namespace) -> str:
    positional = args.data_dir
    option = args.data_dir_option
    if positional and option and Path(positional) != Path(option):
        raise EvaluationError(
            "Data directory was supplied twice with different values; use either the "
            "positional argument or --data-dir."
        )
    return str(option or positional or "data/finqa")


def _run(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    if args.command == "data-summary":
        payload = summarize_data_dir(
            _data_directory_argument(args),
            enforce_expected_size=not args.no_enforce_size,
        )
        return payload, 0 if payload["ok"] else 1
    if args.command == "verify-repo":
        report = verify_repository(
            args.root,
            data_dir=args.data_dir,
            results_dir=args.results_dir,
        )
        return report.to_dict(), 0 if report.ok else 1
    if args.command == "evaluate":
        report = evaluate_files(
            _dataset_argument(args),
            args.predictions,
            require_complete=not args.allow_partial,
        )
        payload = report.to_dict(include_details=args.include_details)
        return payload, 0
    if args.command == "compare":
        return compare_reports(
            evaluate_files(args.data_file, args.baseline),
            evaluate_files(args.data_file, args.candidate),
            resamples=args.resamples,
            seed=args.seed,
        ), 0
    if args.command == "retrieve":
        samples = load_split(args.data_file)
        if not 0 <= args.index < len(samples):
            raise EvaluationError("Report index is outside the dataset")
        sample = samples[args.index]
        question = args.question if args.question is not None else sample["qa"]["question"]
        return {
            "schema": "ace-finqa.retrieved-evidence.v1",
            "sample_id": sample.get("id"),
            "question": question,
            "context_mode": "retrieved",
            "evidence": [unit.to_dict() for unit in retrieve(sample, question, top_k=args.top_k)],
        }, 0
    if args.command == "benchmark-retrieval":
        payload = benchmark_retrieval(load_split(args.data_file), top_ks=args.top_k)
        payload["dataset_sha256"] = sha256_file(args.data_file)
        return payload, 0
    if args.command == "prepare-prompts":
        samples = load_split(args.data_file)
        playbook = Path(args.playbook).read_text(encoding="utf-8") if args.playbook else None
        spec = PromptSpec(
            DEFAULT_SYSTEM_PROMPT, context_mode=ContextMode(args.context_mode), top_k=args.top_k
        )
        return {
            "schema": "ace-finqa.prompts.v1",
            "context_mode": args.context_mode,
            "top_k": args.top_k if args.context_mode == "retrieved" else None,
            "dataset_sha256": sha256_file(args.data_file),
            "playbook_sha256": sha256_file(args.playbook) if args.playbook else None,
            "prompt_profile": "core-zero-shot-v1",
            "records": [
                {
                    "index": index,
                    "sample_id": sample.get("id"),
                    "messages": build_messages(sample, spec, playbook=playbook),
                }
                for index, sample in enumerate(samples)
            ],
        }, 0
    raise EvaluationError(f"Unknown command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run a CLI command and return a process-style exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        payload, exit_code = _run(args)
        content = _encode(payload, pretty=args.pretty)
        if getattr(args, "output", None):
            _write_atomic(args.output, content)
        print(content)
        return exit_code
    except (DatasetError, EvaluationError, OSError, UnicodeError, ValueError) as exc:
        error = {
            "schema": "ace-finqa.cli-error.v1",
            "ok": False,
            "error": type(exc).__name__,
            "message": str(exc),
        }
        print(_encode(error, pretty=getattr(args, "pretty", False)), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover - exercised by python -m ace_finqa
    raise SystemExit(main())

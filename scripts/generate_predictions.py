"""Run exported prompts with a local vLLM model and save evaluator-ready predictions."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from ace_finqa.data import sha256_file
from ace_finqa.evaluation import normalize_predictions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompts", type=Path, required=True)
    parser.add_argument("--model", required=True, help="Hugging Face model repository")
    parser.add_argument("--revision", required=True, help="Immutable 40-character model commit")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--max-model-len", type=int, default=4096)
    parser.add_argument("--dtype", choices=["auto", "float16", "bfloat16"], default="auto")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        parser.error("--revision must be an immutable 40-character model commit")
    if args.max_tokens < 1 or args.max_model_len <= args.max_tokens:
        parser.error("Require 0 < --max-tokens < --max-model-len")
    metadata_path = args.output.with_suffix(args.output.suffix + ".meta.json")
    if args.output.exists() or metadata_path.exists():
        parser.error("Choose a new output path; existing predictions/metadata are preserved")
    payload = json.loads(args.prompts.read_text(encoding="utf-8"))
    if payload.get("schema") != "ace-finqa.prompts.v1" or not payload.get("records"):
        parser.error("Expected non-empty ace-finqa.prompts.v1 input")
    records = payload["records"]
    normalize_predictions(records, dataset_size=len(records))
    for row in records:
        messages = row.get("messages")
        if (
            not isinstance(messages, list)
            or not messages
            or any(
                not isinstance(m, dict)
                or not isinstance(m.get("content"), str)
                or m.get("role") not in {"system", "user", "assistant"}
                for m in messages
            )
        ):
            parser.error("Every prompt record must contain valid chat messages")

    # Optional CUDA dependencies are imported only for an explicitly requested run.
    from vllm import LLM, SamplingParams

    started = datetime.now(timezone.utc).isoformat()
    model = LLM(
        model=args.model,
        revision=args.revision,
        tokenizer_revision=args.revision,
        seed=args.seed,
        dtype=args.dtype,
        max_model_len=args.max_model_len,
        trust_remote_code=False,
    )
    tokenizer = model.get_tokenizer()
    prompts = [
        tokenizer.apply_chat_template(
            row["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        for row in records
    ]
    for row, prompt in zip(records, prompts, strict=True):
        tokens = tokenizer.encode(prompt, add_special_tokens=False)
        if len(tokens) + args.max_tokens > args.max_model_len:
            parser.error(
                f"Prompt {row['index']} exceeds the context budget; increase --max-model-len"
            )
    generated = model.generate(
        prompts, SamplingParams(temperature=0, seed=args.seed, max_tokens=args.max_tokens)
    )
    if len(generated) != len(records):
        raise RuntimeError("Inference backend returned incomplete prediction coverage")
    predictions = [
        {
            "index": row["index"],
            "sample_id": row.get("sample_id"),
            "output": result.outputs[0].text,
            "finish_reason": result.outputs[0].finish_reason,
        }
        for row, result in zip(records, generated, strict=True)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        for row in predictions:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=False
    )
    metadata = {
        "schema": "ace-finqa.inference-run.v1",
        "git_commit": revision.stdout.strip() if revision.returncode == 0 else None,
        "dirty_worktree": bool(status.stdout) if status.returncode == 0 else None,
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "model_revision": args.revision,
        "vllm_version": version("vllm"),
        "seed": args.seed,
        "temperature": 0,
        "max_tokens": args.max_tokens,
        "max_model_len": args.max_model_len,
        "dtype": args.dtype,
        "enable_thinking": False,
        "prompt_profile": payload["prompt_profile"],
        "context_mode": payload["context_mode"],
        "playbook_sha256": payload.get("playbook_sha256"),
        "dataset_sha256": payload["dataset_sha256"],
        "prompts_sha256": sha256_file(args.prompts),
        "predictions_sha256": sha256_file(args.output),
        "records": len(predictions),
        "length_stopped": sum(row["finish_reason"] == "length" for row in predictions),
    }
    with metadata_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(metadata, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(f"Saved {len(predictions)} predictions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

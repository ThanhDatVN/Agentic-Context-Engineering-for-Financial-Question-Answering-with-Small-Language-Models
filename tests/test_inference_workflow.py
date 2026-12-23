import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ace_finqa.cli import main as cli_main
from ace_finqa.data import sha256_file
from scripts import generate_predictions


class InferenceWorkflowTests(unittest.TestCase):
    def invoke(self, arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cli_main(arguments)
        self.assertEqual(code, 0)
        return json.loads(output.getvalue())

    def test_export_infer_evaluate_round_trip_preserves_ids_and_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "dev.json"
            prompts = root / "prompts.json"
            predictions = root / "predictions.jsonl"
            data.write_text(
                json.dumps(
                    [
                        {
                            "id": "report-a",
                            "pre_text": ["There are two units."],
                            "post_text": [],
                            "table": [["metric", "value"], ["units", "2"]],
                            "qa": {
                                "question": "What is one plus one?",
                                "program": "add(1,1)",
                                "exe_ans": 2,
                                "gold_inds": {"text_0": "GOLD_ONLY_HINT"},
                            },
                        }
                    ]
                ),
                encoding="utf-8",
            )
            exported = self.invoke(
                [
                    "prepare-prompts",
                    "--data-file",
                    str(data),
                    "--context-mode",
                    "retrieved",
                    "--output",
                    str(prompts),
                ]
            )
            prompt_text = json.dumps(exported["records"][0]["messages"])
            self.assertNotIn("GOLD_ONLY_HINT", prompt_text)
            self.assertNotIn("add(1,1)", prompt_text)
            self.assertEqual(exported["dataset_sha256"], sha256_file(data))
            backend = Mock()
            backend.get_tokenizer.return_value.apply_chat_template.return_value = "rendered"
            backend.get_tokenizer.return_value.encode.return_value = [1, 2, 3]
            backend.generate.return_value = [
                SimpleNamespace(
                    outputs=[
                        SimpleNamespace(text="```plaintext\nadd(1,1)\n```", finish_reason="stop")
                    ]
                )
            ]
            fake_vllm = SimpleNamespace(LLM=Mock(return_value=backend), SamplingParams=Mock())
            argv = [
                "generate_predictions",
                "--prompts",
                str(prompts),
                "--model",
                "Qwen/Qwen3-8B",
                "--revision",
                "a" * 40,
                "--output",
                str(predictions),
            ]
            with (
                patch.dict(sys.modules, {"vllm": fake_vllm}),
                patch.object(sys, "argv", argv),
                patch.object(generate_predictions, "version", return_value="test-backend"),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(generate_predictions.main(), 0)
            scored = self.invoke(
                [
                    "evaluate",
                    "--data-file",
                    str(data),
                    "--predictions",
                    str(predictions),
                    "--include-details",
                ]
            )
            self.assertEqual(scored["counts"]["execution_correct"], 1)
            self.assertEqual(scored["details"][0]["sample_id"], "report-a")
            metadata = json.loads(predictions.with_suffix(".jsonl.meta.json").read_text())
            self.assertEqual(metadata["predictions_sha256"], sha256_file(predictions))
            self.assertEqual(metadata["prompts_sha256"], sha256_file(prompts))
            self.assertEqual(metadata["context_mode"], "retrieved")
            original = predictions.read_bytes()
            with (
                patch.object(sys, "argv", argv),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                generate_predictions.main()
            self.assertEqual(predictions.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

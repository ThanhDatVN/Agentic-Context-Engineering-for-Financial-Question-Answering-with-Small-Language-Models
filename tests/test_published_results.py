import unittest

from scripts.run_analysis import baseline_outcomes, summary


class PublishedBaselineTests(unittest.TestCase):
    def sample(self):
        return {"id": "report-a", "qa": {"program": "add(1,1)"}}

    def prediction(self):
        return {
            "index": 0,
            "sample_id": "report-a",
            "program": "add(1,1)",
            "evaluation": {
                "metric_profile": "legacy-notebook",
                "execution_accuracy": False,
                "program_accuracy": False,
            },
        }

    def test_published_baseline_preserves_source_judgment_without_rescoring(self):
        records = baseline_outcomes([self.sample()], [self.prediction()])
        self.assertEqual(summary(records)["execution_correct"], 0)
        self.assertEqual(summary(records)["program_correct"], 0)

    def test_string_false_is_rejected_instead_of_being_counted_as_true(self):
        prediction = self.prediction()
        prediction["evaluation"]["execution_accuracy"] = "False"
        with self.assertRaisesRegex(ValueError, "must be a boolean"):
            baseline_outcomes([self.sample()], [prediction])

    def test_source_judgments_require_matching_question_identity(self):
        prediction = self.prediction()
        prediction["sample_id"] = "another-report"
        with self.assertRaisesRegex(ValueError, "sample ID mismatch"):
            baseline_outcomes([self.sample()], [prediction])


if __name__ == "__main__":
    unittest.main()

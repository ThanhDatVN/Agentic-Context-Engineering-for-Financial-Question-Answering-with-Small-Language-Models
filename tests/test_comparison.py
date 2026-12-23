import unittest

from ace_finqa.comparison import compare_reports, paired_accuracy
from ace_finqa.evaluation import EvaluationError, evaluate_predictions


class PairedComparisonTests(unittest.TestCase):
    def test_contingency_and_exact_test_against_known_binomial_result(self):
        result = paired_accuracy([False] * 10, [True] * 10, resamples=100)
        self.assertEqual(result["improved"], 10)
        self.assertEqual(result["regressed"], 0)
        self.assertEqual(result["delta_points"], 100)
        self.assertEqual(result["bootstrap_95_ci_points"], [100, 100])
        self.assertEqual(result["mcnemar_exact_two_sided_p"], 2 / 1024)

    def test_gains_and_regressions_are_paired(self):
        result = paired_accuracy(
            [True, True, False, False], [True, False, True, True], resamples=100
        )
        self.assertEqual((result["both_correct"], result["both_wrong"]), (1, 0))
        self.assertEqual((result["improved"], result["regressed"]), (2, 1))
        self.assertEqual(result["delta_points"], 25)
        self.assertEqual(result["mcnemar_exact_two_sided_p"], 1)

    def test_identical_pairs_have_no_uncertainty_in_difference(self):
        result = paired_accuracy([True, False], [True, False], resamples=100)
        self.assertEqual(result["bootstrap_95_ci_points"], [0, 0])
        self.assertEqual(result["mcnemar_exact_two_sided_p"], 1)

    def test_seed_makes_bootstrap_reproducible(self):
        args = ([False, True, True], [True, False, True])
        self.assertEqual(
            paired_accuracy(*args, resamples=100, seed=9),
            paired_accuracy(*args, resamples=100, seed=9),
        )

    def test_invalid_pairs_fail(self):
        for before, after in (([], []), ([True], [True, False]), (["False"], [True])):
            with self.assertRaises(EvaluationError):
                paired_accuracy(before, after, resamples=100)

    def test_prediction_id_detects_wrong_dataset_order(self):
        samples = [
            {
                "id": "report-a",
                "table": [["metric", "value"], ["one", "1"]],
                "qa": {
                    "question": "one plus one",
                    "program": "add(1,1)",
                    "exe_ans": 2,
                },
            }
        ]
        with self.assertRaisesRegex(EvaluationError, "sample_id mismatch"):
            evaluate_predictions(samples, [{"sample_id": "report-b", "program": "add(1,1)"}])

    def test_reports_with_different_gold_questions_fail(self):
        samples = [
            {
                "id": "a",
                "table": [["metric", "value"], ["one", "1"]],
                "qa": {
                    "question": "one plus one",
                    "program": "add(1,1)",
                    "exe_ans": 2,
                },
            }
        ]
        left = evaluate_predictions(samples, ["add(1,1)"])
        samples[0]["qa"]["question"] = "another question"
        right = evaluate_predictions(samples, ["add(1,1)"])
        with self.assertRaisesRegex(EvaluationError, "alignment mismatch"):
            compare_reports(left, right, resamples=100)


if __name__ == "__main__":
    unittest.main()

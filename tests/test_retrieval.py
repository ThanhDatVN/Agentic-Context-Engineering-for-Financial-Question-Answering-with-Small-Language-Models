import copy
import unittest

from ace_finqa.prompting import ContextBuildError, ContextMode, build_context
from ace_finqa.retrieval import benchmark_retrieval, evidence_units, retrieve


def sample():
    return {
        "pre_text": ["Operating costs were 50."],
        "post_text": ["Total revenue was 100."],
        "table": [["metric", "2015"], ["profit", "30"]],
        "qa": {"question": "What was profit?", "gold_inds": {"table_1": "profit was 30"}},
    }


class RetrievalTests(unittest.TestCase):
    def test_retrieves_matching_row_with_column_header_and_source_id(self):
        found = retrieve(sample(), "profit", top_k=1)
        self.assertEqual(found[0].evidence_id, "table_1")
        self.assertIn("2015: 30", found[0].text)
        self.assertGreater(found[0].score, 0)

    def test_ranker_does_not_need_or_read_qa_or_upstream_rankings(self):
        report = sample()
        expected = retrieve(report, "profit")
        del report["qa"]
        report["table_retrieved"] = [{"ind": "table_999", "score": float("inf")}]
        self.assertEqual(retrieve(report, "profit"), expected)

    def test_text_indices_cover_pre_then_post_and_header_has_own_id(self):
        ids = {unit.evidence_id: unit.text for unit in evidence_units(sample())}
        self.assertIn("revenue", ids["text_1"])
        self.assertIn("2015", ids["table_0"])

    def test_hand_computed_complete_recall(self):
        result = benchmark_retrieval([sample()], top_ks=[1])
        self.assertEqual(result["by_top_k"]["1"]["macro_evidence_recall_pct"], 100)
        self.assertEqual(result["by_top_k"]["1"]["all_evidence_recovered_count"], 1)

    def test_missing_annotation_fails_instead_of_dropping_question(self):
        report = sample()
        report["qa"]["gold_inds"] = {"table_999": "missing"}
        with self.assertRaises(ContextBuildError):
            benchmark_retrieval([report])

    def test_retrieved_prompt_does_not_contain_gold_only_hint(self):
        report = sample()
        report["qa"]["gold_inds"] = {"text_0": "GOLD_ONLY_SECRET"}
        context = build_context(report, ContextMode.RETRIEVED, top_k=1)
        self.assertIn("[table_1]", context)
        self.assertNotIn("GOLD_ONLY_SECRET", context)

    def test_oracle_header_annotation_is_supported(self):
        report = copy.deepcopy(sample())
        report["qa"]["gold_inds"] = {"table_0": "header"}
        self.assertIn("2015", build_context(report, ContextMode.ORACLE))

    def test_invalid_requests_fail(self):
        for top_k in (0, -1):
            with self.assertRaises(ContextBuildError):
                retrieve(sample(), "profit", top_k=top_k)
        with self.assertRaises(ContextBuildError):
            retrieve({}, "profit")


if __name__ == "__main__":
    unittest.main()

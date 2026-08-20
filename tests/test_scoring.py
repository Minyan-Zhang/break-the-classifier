from __future__ import annotations

import unittest

from app import score_knowledge, score_sus


class ScoringTests(unittest.TestCase):
    def test_sus_reference_scoring(self):
        positive_pattern = [5, 1, 5, 1, 5, 1, 5, 1, 5, 1]
        negative_pattern = [1, 5, 1, 5, 1, 5, 1, 5, 1, 5]
        self.assertEqual(score_sus(positive_pattern), 100.0)
        self.assertEqual(score_sus(negative_pattern), 0.0)

    def test_knowledge_score(self):
        answers = {
            "confidence": "not_guarantee",
            "severity": "can_be_nonlinear",
            "explanation": "model_evidence_not_causality",
            "robustness": "varies_by_image_and_transform",
        }
        self.assertEqual(score_knowledge(answers), 4)


if __name__ == "__main__":
    unittest.main()

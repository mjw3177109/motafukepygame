import unittest

from tools.verify_parity import compare
from rl.train_gate import verify


class ParityTests(unittest.TestCase):
    def test_same_trace(self):
        sample = [{"action": "up", "state": {"hp": 100}}]
        self.assertEqual(compare(sample, sample), [])

    def test_mismatch(self):
        a = [{"action": "up", "state": {"hp": 100}}]
        b = [{"action": "up", "state": {"hp": 99}}]
        self.assertEqual(compare(a, b)[0]["step"], 0)

    def test_length(self):
        self.assertEqual(compare([{"action": "a", "state": {}}], [])[0]["kind"], "length")

    def test_missing_approval_blocks_training(self):
        with self.assertRaises(ValueError):
            verify({"all_floors_verified": True})

    def test_truthy_strings_do_not_count_as_approval(self):
        evidence = self.valid_evidence()
        evidence["pygame_approved"] = "true"
        with self.assertRaisesRegex(ValueError, "explicitly true"):
            verify(evidence)

    def test_malformed_sha256_is_rejected(self):
        for digest in ("g" * 64, "a" * 63, "a" * 65, 123):
            evidence = self.valid_evidence()
            evidence["original_swf_sha256"] = digest
            with self.subTest(digest=digest), self.assertRaisesRegex(ValueError, "64 hexadecimal"):
                verify(evidence)

    def test_empty_or_untyped_replay_references_are_rejected(self):
        for references in ([], "capture.json", [""], [None]):
            evidence = self.valid_evidence()
            evidence["replay_evidence"] = references
            with self.subTest(references=references), self.assertRaisesRegex(ValueError, "non-empty list"):
                verify(evidence)

    @staticmethod
    def valid_evidence():
        return {
            "all_floors_verified": True,
            "all_events_verified": True,
            "pygame_approved": True,
            "html5_approved": True,
            "ending_verified": True,
            "original_swf_sha256": "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
            "replay_evidence": ["evidence/floor00.jsonl"],
        }


if __name__ == "__main__":
    unittest.main()

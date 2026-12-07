import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.verify_parity import compare, load_trace
from rl.train_gate import load_signoff, verify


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

    def test_load_trace_rejects_empty_action(self):
        self.assert_invalid_trace('{"action":"  ","state":{}}\n', "action must be a non-empty string")

    def test_load_trace_rejects_non_string_action(self):
        for action in (None, 1, [], {}):
            with self.subTest(action=action):
                self.assert_invalid_trace(
                    __import__("json").dumps({"action": action, "state": {}}) + "\n",
                    "action must be a non-empty string",
                )

    def test_load_trace_requires_state_object(self):
        for state in (None, [], "hp=100", 100):
            with self.subTest(state=state):
                self.assert_invalid_trace(
                    __import__("json").dumps({"action": "up", "state": state}) + "\n",
                    "state must be an object",
                )

    def test_load_trace_rejects_duplicate_keys(self):
        self.assert_invalid_trace(
            '{"action":"up","action":"down","state":{}}\n',
            "duplicate JSON key",
        )

    def test_load_trace_rejects_non_finite_numbers(self):
        self.assert_invalid_trace(
            '{"action":"up","state":{"hp":NaN}}\n',
            "non-standard JSON numeric constant",
        )

    def assert_invalid_trace(self, content, message):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, message):
                load_trace(path)

    def test_signoff_rejects_duplicate_approval_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signoff.json"
            path.write_text('{"all_floors_verified":false,"all_floors_verified":true}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                load_signoff(path)

    def test_signoff_rejects_non_finite_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signoff.json"
            path.write_text('{"all_floors_verified":true,"unused":NaN}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-standard JSON numeric constant"):
                load_signoff(path)

    def test_signoff_requires_top_level_object(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signoff.json"
            path.write_text('[]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must be a JSON object"):
                load_signoff(path)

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

    def test_replay_references_must_exist_inside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_swf(root)
            evidence = self.valid_evidence()
            evidence["original_swf_sha256"] = hashlib.sha256((root / "game.swf").read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "missing or outside"):
                verify(evidence, root)

    def test_replay_references_cannot_escape_repository(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            self.write_swf(root)
            evidence = self.valid_evidence()
            evidence["original_swf_sha256"] = hashlib.sha256((root / "game.swf").read_bytes()).hexdigest()
            evidence["replay_evidence"] = [str(Path(outside) / "capture.json")]
            with self.assertRaisesRegex(ValueError, "repository-relative"):
                verify(evidence, root)

    def test_replay_signoff_rejects_hash_not_matching_repository_swf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_swf(root)
            self.write_replay(root, '{"action":"up","state":{"hp":100}}\n')
            evidence = self.valid_evidence()
            with self.assertRaisesRegex(ValueError, "does not match repository game.swf"):
                verify(evidence, root)

    def test_replay_signoff_rejects_existing_but_malformed_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_swf(root)
            self.write_replay(root, '{"step":0}\n')
            evidence = self.valid_evidence()
            evidence["original_swf_sha256"] = hashlib.sha256((root / "game.swf").read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "valid non-empty action/state JSONL"):
                verify(evidence, root)

    def test_valid_replay_reference_and_swf_hash_are_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_swf(root)
            self.write_replay(root, '{"action":"up","state":{"hp":100}}\n')
            evidence = self.valid_evidence()
            evidence["original_swf_sha256"] = hashlib.sha256((root / "game.swf").read_bytes()).hexdigest()
            verify(evidence, root)

    @staticmethod
    def write_swf(root):
        (root / "game.swf").write_bytes(b"test swf fixture")

    @staticmethod
    def write_replay(root, content):
        replay = root / "evidence" / "floor00.jsonl"
        replay.parent.mkdir()
        replay.write_text(content, encoding="utf-8")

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

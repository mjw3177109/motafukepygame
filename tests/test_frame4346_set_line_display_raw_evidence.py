"""Source-anchored raw AVM1 envelope regression for Frame 4346 SetLineDisplay."""
import hashlib
import json
import unittest
from pathlib import Path

from tools.build_original_action_inventory import inventory
from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_frame4346_set_line_display_raw_evidence_v1.json"


class Frame4346SetLineDisplayRawEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.raw = (ROOT / "game.swf").read_bytes()
        cls.index = inventory(cls.raw)
        cls.source = cls.expected["source"]
        cls.tag = next(
            row for row in cls.index["records"]
            if row["container"] == cls.source["container"]
            and row["frame"] == cls.source["frame"]
            and row["tag_code"] == cls.source["tag_code"]
            and row["tag_offset"] == cls.source["tag_offset"]
        )
        cls.payload = bytes.fromhex(cls.tag["payload_hex"])
        cls.recovered = recover_define_function_envelope(
            cls.payload, cls.expected["function"]["action_offset"]
        )

    def test_raw_swf_and_doaction_tag_identity(self):
        source = self.source
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), source["swf_sha256"])
        self.assertEqual(self.tag["payload_offset"], source["payload_offset"])
        self.assertEqual(self.tag["payload_length"], source["payload_length"])
        self.assertEqual(self.tag["payload_sha256"], source["payload_sha256"])
        self.assertEqual(len(self.payload), source["payload_length"])

    def test_set_line_display_function_envelope_and_adjacent_boundary(self):
        expected = self.expected["function"]
        actual = self.recovered
        self.assertEqual(actual["name"], expected["name"])
        self.assertEqual(actual["action_offset"], expected["action_offset"])
        self.assertEqual(actual["action_length"], expected["action_length"])
        self.assertEqual(actual["code_size"], expected["code_size"])
        self.assertEqual(actual["code_start"], expected["code_start"])
        self.assertEqual(actual["code_end"], expected["code_end"])
        self.assertEqual(actual["code_end"], expected["next_function_action_offset"])

    def test_raw_function_body_hash_and_control_flow_targets(self):
        expected = self.expected["function"]
        body = self.payload[expected["code_start"]:expected["code_end"]]
        self.assertEqual(hashlib.sha256(body).hexdigest(), expected["code_sha256"])
        self.assertEqual(self.recovered["code_records"], expected["code_records"])
        self.assertEqual(self.recovered["branch_count"], expected["branch_count"])
        self.assertEqual(
            sum(not (row["target"] >= 0 and row["target"] <= expected["code_size"])
                for row in self.recovered["branches"]),
            expected["invalid_branch_targets"],
        )
        self.assertTrue(all(
            row["target"] >= 0 and row["target"] <= expected["code_size"]
            for row in self.recovered["branches"]
        ))

    def test_fixture_does_not_claim_execution_or_gameplay_parity(self):
        interpretation = self.expected["interpretation"]
        self.assertFalse(interpretation["semantic_execution"])
        self.assertFalse(interpretation["gameplay_parity_verified"])
        self.assertIn("0d0b0827", self.source["payload_sha256"])


if __name__ == "__main__":
    unittest.main()

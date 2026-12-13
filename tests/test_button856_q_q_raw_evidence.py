"""Pin raw Button 856 Q/q condition bytes independently of FFDec text export."""
import hashlib
from pathlib import Path
import unittest

from tools.decode_button_actions import extract

ROOT = Path(__file__).resolve().parents[1]
SWF = ROOT / "game.swf"
EXPECTED_SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
EXPECTED_ACTION_SHA256 = "81817fc42d863be4d923fc11eedb3a5b1ca22c9c126eccdd4c6624d5fe2e54df"


class Button856QKeyRawEvidenceTests(unittest.TestCase):
    def test_q_and_lowercase_q_share_identical_raw_action_stream(self):
        raw = SWF.read_bytes()
        report = extract(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED_SWF_SHA256)
        self.assertFalse(report["semantic_interpretation"])

        button = next(item for item in report["buttons"] if item["character_id"] == 856)
        by_key = {
            condition["decoded_condition"]["key_name"]: condition
            for condition in button["conditions"]
        }
        upper = by_key["Q"]
        lower = by_key["q"]

        # The condition key codes differ (81 vs 113), but the AVM1 action
        # byte stream following each BUTTONCONDACTION header is byte-identical.
        self.assertEqual(upper["decoded_condition"]["key_code"], 81)
        self.assertEqual(lower["decoded_condition"]["key_code"], 113)
        self.assertEqual(upper["action_hex"], lower["action_hex"])
        self.assertEqual(upper["action_sha256"], EXPECTED_ACTION_SHA256)
        self.assertEqual(lower["action_sha256"], EXPECTED_ACTION_SHA256)
        self.assertEqual(upper["action_bytes"], 271)
        self.assertEqual(lower["action_bytes"], 271)
        self.assertEqual(len(upper["records"]), 53)
        self.assertEqual(len(lower["records"]), 53)
        self.assertEqual(
            [record["name"] for record in upper["records"]],
            [record["name"] for record in lower["records"]],
        )


if __name__ == "__main__":
    unittest.main()

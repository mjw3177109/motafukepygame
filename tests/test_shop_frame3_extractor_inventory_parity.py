"""Cross-check Sprite 671 Frame 3 extraction against the independent SWF inventory.

This test reads the repository's original game.swf. It does not execute AVM1.
"""
import hashlib
import json
import unittest
from pathlib import Path

from tools.build_original_action_inventory import inventory
from tools.extract_sprite_actions import extract

ROOT = Path(__file__).resolve().parents[1]
SWF = ROOT / "game.swf"
FIXTURE = ROOT / "data/original_shop_frame3_action_payload.json"


class ShopFrame3ExtractorInventoryParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = SWF.read_bytes()
        cls.extracted = extract(raw, sprite_id=671, frame_number=3)
        cls.inventory = inventory(raw)
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_independent_parsers_identify_exactly_one_same_doaction_tag(self):
        candidates = [
            row for row in self.inventory["records"]
            if row["container"] == "root/sprite:671"
            and row["frame"] == 3
            and row["tag_code"] == 12
        ]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(len(self.extracted["actions"]), 1)

        extracted = self.extracted["actions"][0]
        indexed = candidates[0]
        self.assertEqual(extracted["tag_body_offset"], indexed["tag_offset"])
        self.assertEqual(extracted["payload_body_offset"], indexed["payload_offset"])
        self.assertEqual(extracted["payload_length"], indexed["payload_length"])
        self.assertEqual(extracted["action_sha256"], indexed["payload_sha256"])
        self.assertEqual(extracted["action_hex"], indexed["payload_hex"])

    def test_both_extractors_match_pinned_fixture_coordinates_and_bytes(self):
        source = self.fixture["source"]
        extracted = self.extracted["actions"][0]
        payload = bytes.fromhex(extracted["action_hex"])

        self.assertEqual(self.extracted["swf_sha256"], source["swf_sha256"])
        self.assertEqual(extracted["sprite_id"], source["sprite_id"])
        self.assertEqual(extracted["frame_number"], source["frame_number"])
        self.assertEqual(extracted["tag_code"], source["tag_code"])
        self.assertEqual(extracted["tag_body_offset"], source["tag_body_offset"])
        self.assertEqual(extracted["payload_body_offset"], source["payload_body_offset"])
        self.assertEqual(extracted["payload_length"], source["payload_length"])
        self.assertEqual(hashlib.sha256(payload).hexdigest(), source["action_sha256"])
        self.assertEqual(extracted["action_hex"], self.fixture["action_hex"])
        self.assertFalse(self.extracted["semantic_interpretation"])
        self.assertFalse(self.inventory["semantic_execution"])


if __name__ == "__main__":
    unittest.main()

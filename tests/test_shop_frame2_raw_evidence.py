"""Pin Sprite 671 frame-2 raw DoAction bytes and cross-check both SWF walkers.

This is source identity evidence only. It does not execute AVM1 or approve
any shop transaction semantics.
"""
import hashlib
import json
import unittest
from pathlib import Path

from tools.build_original_action_inventory import inventory
from tools.extract_sprite_actions import extract

ROOT = Path(__file__).resolve().parents[1]
SWF = ROOT / "game.swf"
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


class ShopFrame2RawEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = SWF.read_bytes()
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.extracted = extract(cls.raw, sprite_id=671, frame_number=2)
        cls.inventory = inventory(cls.raw)

    def test_fixture_identity_and_payload_hash(self):
        source = self.fixture["source"]
        payload = bytes.fromhex(self.fixture["action_hex"])
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), source["swf_sha256"])
        self.assertEqual(source["sprite_id"], 671)
        self.assertEqual(source["frame_number"], 2)
        self.assertEqual(source["declared_frame_count"], 9)
        self.assertEqual(source["tag_code"], 12)
        self.assertEqual(source["tag_body_offset"], 617756)
        self.assertEqual(source["payload_body_offset"], 617762)
        self.assertEqual(source["payload_length"], 880)
        self.assertEqual(len(payload), 880)
        self.assertEqual(
            hashlib.sha256(payload).hexdigest(),
            "ab93fcdde508526175c675179b2ec3c161faeaacc93c0ab9071c4143e2d13819",
        )
        self.assertEqual(source["action_sha256"],
                         "ab93fcdde508526175c675179b2ec3c161faeaacc93c0ab9071c4143e2d13819")
        self.assertFalse(source["semantic_interpretation"])

    def test_independent_swf_walkers_match_the_pinned_frame2_tag(self):
        candidates = [
            row for row in self.inventory["records"]
            if row["container"] == "root/sprite:671"
            and row["frame"] == 2
            and row["tag_code"] == 12
        ]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(len(self.extracted["actions"]), 1)
        indexed = candidates[0]
        extracted = self.extracted["actions"][0]
        source = self.fixture["source"]
        self.assertEqual(self.inventory["source_sha256"], source["swf_sha256"])
        self.assertEqual(self.extracted["swf_sha256"], source["swf_sha256"])
        self.assertEqual(extracted["tag_body_offset"], indexed["tag_offset"])
        self.assertEqual(extracted["payload_body_offset"], indexed["payload_offset"])
        self.assertEqual(extracted["payload_length"], indexed["payload_length"])
        self.assertEqual(extracted["action_sha256"], indexed["payload_sha256"])
        self.assertEqual(extracted["action_hex"], indexed["payload_hex"])
        self.assertEqual(extracted["action_hex"], self.fixture["action_hex"])
        self.assertFalse(self.extracted["semantic_interpretation"])
        self.assertFalse(self.inventory["semantic_execution"])


if __name__ == "__main__":
    unittest.main()

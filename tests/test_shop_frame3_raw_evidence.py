"""Pin raw Sprite 671 frame-3 DoAction bytes without claiming semantics."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame3_action_payload.json"


class ShopFrame3RawEvidenceTests(unittest.TestCase):
    def test_payload_matches_original_swf_identity_and_hash(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        source = fixture["source"]
        payload = bytes.fromhex(fixture["action_hex"])
        self.assertEqual(source["swf_sha256"],
            "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9")
        self.assertEqual(source["sprite_id"], 671)
        self.assertEqual(source["frame_number"], 3)
        self.assertEqual(source["declared_frame_count"], 9)
        self.assertEqual(source["tag_code"], 12)
        self.assertEqual(source["tag_body_offset"], 618692)
        self.assertEqual(source["payload_body_offset"], 618698)
        self.assertEqual(len(payload), source["payload_length"])
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         source["action_sha256"])
        self.assertFalse(source["semantic_interpretation"])

    def test_frame3_raw_evidence_does_not_expand_approved_transactions(self):
        shop = json.loads((ROOT / "data/original_shop_transactions_static.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual({row["frame"] for row in shop["transactions"]}, {2, 4})
        self.assertEqual({row["frame"] for row in shop["exit"]}, {2, 4})


if __name__ == "__main__":
    unittest.main()

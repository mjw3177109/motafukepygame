"""Regression for independently repeated FFDec shop-frame source exports."""
import hashlib
import json
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "data/original_shop_ffdec_exports_v1.json"


class OriginalShopFFDecExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.exports = cls.data["exports"]

    def test_source_identity_and_independent_export_provenance(self):
        source = self.data["source"]
        self.assertEqual(source["swf_sha256"], "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9")
        self.assertEqual(source["workflow_run_id"], 48704135321)
        self.assertEqual(source["artifact_id"], 16481704037)
        self.assertTrue(source["independent_repeat_exports_byte_identical"])
        self.assertEqual(source["semantic_status"], "source_text_only_not_runtime_verified")

    def test_export_text_hashes_are_fixed(self):
        for frame, row in self.exports.items():
            with self.subTest(frame=frame):
                digest = hashlib.sha256(row["text"].encode("utf-8")).hexdigest()
                self.assertEqual(digest, row["sha256"])

    def test_frame3_records_money_gate_and_three_purchase_effects(self):
        source = self.exports["frame_3"]["text"]
        self.assertIn("function Case_buy_02()", source)
        self.assertIn("_root.Now_money >= 100", source)
        self.assertEqual(source.count("_root.Now_money -= 100;"), 3)
        self.assertIn("_root.Now_hp += 4000;", source)
        self.assertIn("_root.Now_gong += 20;", source)
        self.assertIn("_root.Now_fang += 20;", source)
        self.assertIn("this.gotoAndPlay(\"end\");", source)

    def test_frame5_records_key_exchange_values_and_insufficient_key_branches(self):
        source = self.exports["frame_5"]["text"]
        self.assertIn("function Case_buy_04()", source)
        for key, amount in (("yellow", 7), ("blue", 35), ("red", 70)):
            with self.subTest(key=key):
                self.assertIn(f"_root.Now_{key} >= 1", source)
                self.assertIn(f"_root.Now_{key} -= 1;", source)
                self.assertIn(f"_root.Now_money += {amount};", source)
                self.assertIn(f"_root.mt_Mykey.Key_{key} = _root.Now_{key};", source)
        self.assertIn("this.gotoAndStop(\"end\");", source)

    def test_exports_are_source_text_not_runtime_approval(self):
        self.assertFalse(self.data["source"].get("pygame_runtime_verified", False))
        self.assertFalse(self.data["source"].get("html5_runtime_verified", False))
        self.assertFalse(self.data["source"].get("flash_runtime_parity_verified", False))


if __name__ == "__main__":
    unittest.main()

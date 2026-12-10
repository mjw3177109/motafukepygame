"""Structural AVM1 regression for the pinned Sprite 671 frame-3 payload.

This checks instruction framing and branch boundaries only. It does not
interpret stack effects, execute AVM1, or infer shop transaction semantics.
"""
import json
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame3_action_payload.json"


class ShopFrame3Avm1StructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.source = fixture["source"]
        cls.payload = bytes.fromhex(fixture["action_hex"])
        cls.records = decode_actions(cls.payload)

    def test_decoder_consumes_exactly_880_bytes_into_205_records(self):
        self.assertEqual(len(self.payload), 880)
        self.assertEqual(len(self.records), 205)
        self.assertEqual(self.records[0]["offset"], 0)
        self.assertEqual(self.records[-1]["name"], "End")
        self.assertEqual(self.records[-1]["offset"], 879)
        self.assertEqual(self.records[-1]["length"], 0)

    def test_conditional_and_unconditional_branches_land_on_record_boundaries(self):
        branches = [
            (row["offset"], row["name"], row["branch_target_offset"])
            for row in self.records
            if "branch_target_offset" in row
        ]
        self.assertEqual(branches, [
            (199, "If", 775),
            (225, "If", 313),
            (251, "If", 452),
            (277, "If", 591),
            (303, "If", 730),
            (308, "Jump", 770),
            (447, "Jump", 770),
            (586, "Jump", 770),
            (725, "Jump", 770),
            (770, "Jump", 867),
            (797, "If", 847),
            (842, "Jump", 867),
        ])
        boundaries = {row["offset"] for row in self.records}
        self.assertTrue(all(target in boundaries for _, _, target in branches))

    def test_decoded_pool_and_push_symbols_remain_source_addressable(self):
        pools = [row["constant_pool"] for row in self.records if "constant_pool" in row]
        self.assertEqual(len(pools), 1)
        self.assertEqual(pools[0], [
            "_root", "Now_money", "this", "Now_case_id", "Now_hp",
            "mt_Mylife", "My_hp", "My_money", "music_11", "PlaySound",
            "Now_gong", "My_gong", "Now_fang", "My_fang", "music_07",
            "end", "gotoAndPlay", "music_09",
        ])
        pushed_constants = [
            value["constant_value"]
            for row in self.records
            for value in row.get("push_values", [])
            if "constant_value" in value
        ]
        self.assertIn("Case_buy_02", pushed_constants)
        self.assertFalse(self.source["semantic_interpretation"])


if __name__ == "__main__":
    unittest.main()

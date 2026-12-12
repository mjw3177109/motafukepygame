"""Recover Sprite 671 Frame 2's bounded Case_buy_01 AVM1 function envelope.

The test verifies byte layout and branch boundaries only; it does not execute
AVM1 or approve shop transaction semantics.
"""
import json
import unittest
from pathlib import Path

from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


class ShopFrame2Avm1StructureTest(unittest.TestCase):
    def test_case_buy_01_function_body_and_outer_tail_are_bounded(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        source = fixture["source"]
        raw = bytes.fromhex(fixture["action_hex"])

        self.assertEqual(len(raw), source["payload_length"])
        self.assertEqual(source["sprite_id"], 671)
        self.assertEqual(source["frame_number"], 2)

        recovered = recover_define_function_envelope(raw, 157)

        self.assertEqual(recovered["name"], "Case_buy_01")
        self.assertEqual(recovered["parameters"], [])
        self.assertEqual(recovered["action_offset"], 157)
        self.assertEqual(recovered["action_length"], 16)
        self.assertEqual(recovered["code_size"], 691)
        self.assertEqual(recovered["code_start"], 176)
        self.assertEqual(recovered["code_end"], 867)
        self.assertEqual(recovered["code_records"], 199)
        self.assertEqual(recovered["branch_count"], 12)
        self.assertEqual(recovered["trailing_length"], 13)
        self.assertEqual(recovered["trailing_records"], 4)
        self.assertTrue(recovered["trailing_ends_with_end"])
        self.assertTrue(all(
            branch["target"] == recovered["code_size"]
            or 0 <= branch["target"] < recovered["code_size"]
            for branch in recovered["branches"]
        ))
        self.assertFalse(recovered["semantic_interpretation"])
        self.assertFalse(recovered["avm1_execution"])


if __name__ == "__main__":
    unittest.main()

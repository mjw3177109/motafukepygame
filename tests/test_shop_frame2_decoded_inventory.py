"""Source-anchored decoded inventory for Sprite 671 Frame 2 Case_buy_01.

This checks nested ActionRecord decoding against the pinned raw SWF fixture.
It does not emulate the AVM1 operand stack or infer transaction effects.
"""
import json
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions
from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


class ShopFrame2DecodedInventoryTest(unittest.TestCase):
    def test_case_buy_01_decodes_all_records_and_resolves_constant_operands(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        raw = bytes.fromhex(fixture["action_hex"])

        # The original outer ConstantPool occupies the bytes before the
        # DefineFunction header at offset 157.
        outer_records = decode_actions(raw[:157], require_end=False)
        self.assertEqual(len(outer_records), 1)
        pool = outer_records[0]["constant_pool"]
        self.assertEqual(len(pool), 18)

        envelope = recover_define_function_envelope(raw, 157)
        self.assertEqual(envelope["name"], "Case_buy_01")
        actions = decode_actions(
            bytes.fromhex(envelope["code_hex"]),
            require_end=False,
            initial_constant_pool=pool,
        )

        self.assertEqual(len(actions), 199)
        branches = [
            action for action in actions
            if action["name"] in ("Jump", "If")
        ]
        self.assertEqual(len(branches), 12)

        # Every decoded branch must resolve to an instruction boundary or
        # the exclusive end sentinel of this bounded function body.
        for action in branches:
            self.assertIn("branch_target_record_index", action)
            target_index = action["branch_target_record_index"]
            if action.get("branch_target_is_function_end"):
                self.assertEqual(target_index, len(actions))
                self.assertEqual(action["branch_target_offset"], len(bytes.fromhex(envelope["code_hex"])))
            else:
                self.assertGreaterEqual(target_index, 0)
                self.assertLess(target_index, len(actions))

        constant_pushes = [
            value
            for action in actions
            for value in action.get("push_values", [])
            if value.get("type") in (8, 9)
        ]
        self.assertTrue(constant_pushes)
        self.assertTrue(all("constant_value" in value for value in constant_pushes))
        resolved = {value["constant_value"] for value in constant_pushes}
        for expected in ("now_case_id", "Now_money", "My_hp", "My_gong", "My_fang"):
            self.assertIn(expected, resolved)


if __name__ == "__main__":
    unittest.main()

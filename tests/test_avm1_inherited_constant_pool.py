"""Decode bounded nested AVM1 function bodies with their enclosing ConstantPool.

This test verifies operand resolution only; it does not execute AVM1.
"""
import json
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions
from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


class Avm1InheritedConstantPoolTest(unittest.TestCase):
    def test_frame2_function_push_constants_resolve_against_outer_pool(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        raw = bytes.fromhex(fixture["action_hex"])

        # The outer ConstantPool is the first bounded ActionRecord.
        pool_record = decode_actions(raw[:157], require_end=False)[0]
        pool = pool_record["constant_pool"]
        self.assertEqual(len(pool), 18)
        self.assertIn("Now_money", pool)
        self.assertIn("My_hp", pool)
        self.assertIn("My_gong", pool)
        self.assertIn("My_fang", pool)

        envelope = recover_define_function_envelope(raw, 157)
        actions = decode_actions(
            bytes.fromhex(envelope["code_hex"]),
            require_end=False,
            initial_constant_pool=pool,
        )
        resolved = [
            value["constant_value"]
            for action in actions
            for value in action.get("push_values", [])
            if "constant_value" in value
        ]

        self.assertTrue(resolved)
        for expected in ("now_case_id", "Now_money", "My_hp", "My_gong", "My_fang"):
            self.assertIn(expected, resolved)
        self.assertTrue(all(isinstance(value, str) for value in resolved))


if __name__ == "__main__":
    unittest.main()

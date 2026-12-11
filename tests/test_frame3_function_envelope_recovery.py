"""Regression for the bounded Frame 3 DefineFunction envelope recovery."""
import json
import unittest
from pathlib import Path

from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame3_action_payload.json"


class Frame3FunctionEnvelopeRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.stream = bytes.fromhex(fixture["action_hex"])
        cls.result = recover_define_function_envelope(cls.stream, 157)

    def test_recovers_bounded_function_body_and_outer_tail(self):
        result = self.result
        self.assertEqual(result["name"], "Case_buy_02")
        self.assertEqual(result["parameters"], [])
        self.assertEqual(result["action_length"], 16)
        self.assertEqual(result["code_size"], 691)
        self.assertEqual(result["code_start"], 176)
        self.assertEqual(result["code_end"], 867)
        self.assertEqual(result["code_records"], 199)
        self.assertEqual(result["trailing_length"], 13)
        self.assertEqual(result["trailing_records"], 4)
        self.assertTrue(result["trailing_ends_with_end"])

    def test_all_branches_land_on_instruction_or_function_end(self):
        branches = self.result["branches"]
        self.assertEqual(len(branches), 12)
        self.assertEqual(sum(row["targets_function_end"] for row in branches), 2)
        self.assertTrue(all(
            row["target"] >= 0 and row["target"] <= self.result["code_size"]
            for row in branches
        ))

    def test_rejects_truncated_function_body(self):
        with self.assertRaisesRegex(ValueError, "exceeds enclosing DoAction"):
            recover_define_function_envelope(self.stream[:866], 157)

    def test_rejects_wrong_opcode_and_invalid_offset(self):
        with self.assertRaisesRegex(ValueError, "expected ActionDefineFunction"):
            recover_define_function_envelope(self.stream, 156)
        with self.assertRaises(ValueError):
            recover_define_function_envelope(self.stream, -1)


if __name__ == "__main__":
    unittest.main()

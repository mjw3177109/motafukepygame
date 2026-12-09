import unittest

from tools.decode_avm1_actions import decode_actions
from tools.decode_button_actions import decode_action_records


class SharedButtonActionDecoderTests(unittest.TestCase):
    def test_button_adapter_preserves_shared_record_boundaries_and_branch_targets(self):
        raw = bytes.fromhex("99020001001700")
        generic = decode_actions(raw)
        button = decode_action_records(raw)

        self.assertEqual([x["offset"] for x in generic], [x["offset"] for x in button])
        self.assertEqual([x["opcode"] for x in generic], [x["opcode"] for x in button])
        self.assertEqual(button[0]["name"], "ActionJump")
        self.assertEqual(button[0]["branch_target_offset"], generic[0]["branch_target_offset"])
        self.assertEqual(button[0]["branch_target_record_index"],
                         generic[0]["branch_target_record_index"])
        self.assertEqual(button[-1]["name"], "ActionEnd")

    def test_button_adapter_rejects_branch_into_payload_like_generic_decoder(self):
        raw = bytes.fromhex("990200ffff00")
        with self.assertRaisesRegex(ValueError, "not an ActionRecord boundary"):
            decode_actions(raw)
        with self.assertRaisesRegex(ValueError, "not an ActionRecord boundary"):
            decode_action_records(raw)

    def test_button_adapter_rejects_missing_action_end(self):
        raw = bytes.fromhex("1704")
        with self.assertRaisesRegex(ValueError, "no AVM1 End"):
            decode_action_records(raw)


if __name__ == "__main__":
    unittest.main()

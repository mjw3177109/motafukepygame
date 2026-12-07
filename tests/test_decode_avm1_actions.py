import unittest

from tools.decode_avm1_actions import decode_actions


class DecodeAvm1ActionsTests(unittest.TestCase):
    def test_push_string_integer_and_end(self):
        raw = bytes.fromhex("96 0d00 00 4e6f772e687000 07 2a000000 00")
        records = decode_actions(raw)
        self.assertEqual([r["name"] for r in records], ["Push", "End"])
        self.assertEqual(records[0]["push_values"][0]["value"], "Now.hp")
        self.assertEqual(records[0]["push_values"][1]["value"], 42)

    def test_float32_push(self):
        records = decode_actions(bytes.fromhex("96 0500 01 0000803f 00"))
        self.assertEqual(records[0]["push_values"][0]["value"], 1.0)

    def test_unknown_short_opcode_is_preserved(self):
        # AVM1 opcodes >= 0x80 carry a two-byte payload length. 0x7e is
        # an unknown short opcode and therefore has no length field.
        records = decode_actions(bytes.fromhex("7e 00"))
        self.assertEqual(records[0]["name"], "Unknown_0x7e")
        self.assertEqual(records[0]["payload_hex"], "")

    def test_shop_relevant_opcodes_are_named_without_claiming_execution(self):
        raw = bytes.fromhex("4e 4f 52 53 88 0200 0100 00")
        records = decode_actions(raw)
        self.assertEqual(
            [r["name"] for r in records],
            ["GetMember", "SetMember", "CallMethod", "NewMethod", "ConstantPool", "End"],
        )
        self.assertEqual(records[4]["payload_hex"], "0100")

    def test_constant_pool_decodes_counted_nul_strings(self):
        raw = bytes.fromhex("88 1300 0200 4e6f772e687000 4e6f772e6d6f6e657900 00")
        records = decode_actions(raw)
        self.assertEqual(records[0]["constant_pool"], ["Now.hp", "Now.money"])

    def test_constant_pool_rejects_unterminated_string(self):
        raw = bytes.fromhex("88 0500 0100 414243 00")
        with self.assertRaisesRegex(ValueError, "unterminated ConstantPool"):
            decode_actions(raw)

    def test_constant_pool_rejects_trailing_payload(self):
        raw = bytes.fromhex("88 0600 0000 414243 00")
        with self.assertRaisesRegex(ValueError, "trailing bytes"):
            decode_actions(raw)

    def test_truncated_long_action_rejected(self):
        with self.assertRaisesRegex(ValueError, "truncated long action length"):
            decode_actions(bytes.fromhex("96 01"))

    def test_payload_overrun_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds DoAction"):
            decode_actions(bytes.fromhex("96 0500 00"))

    def test_missing_end_rejected(self):
        with self.assertRaisesRegex(ValueError, "no AVM1 End"):
            decode_actions(bytes.fromhex("17"))


if __name__ == "__main__":
    unittest.main()

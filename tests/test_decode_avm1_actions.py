import unittest

from tools.decode_avm1_actions import decode_actions


class DecodeAvm1ActionsTests(unittest.TestCase):
    def test_push_string_integer_and_end(self):
        raw = bytes.fromhex("96 0d00 00 4e6f772e687000 07 2a000000 00")
        records = decode_actions(raw)
        self.assertEqual([r["name"] for r in records], ["Push", "End"])
        self.assertEqual(records[0]["push_values"][0]["value"], "Now.hp")
        self.assertEqual(records[0]["push_values"][0]["raw_hex"], "4e6f772e6870")
        self.assertEqual(records[0]["push_values"][1]["value"], 42)

    def test_float32_push(self):
        records = decode_actions(bytes.fromhex("96 0500 01 0000803f 00"))
        self.assertEqual(records[0]["push_values"][0]["value"], 1.0)

    def test_strict_equals_0x66_is_named_as_short_action(self):
        records = decode_actions(bytes.fromhex("66 00"))
        self.assertEqual(records[0]["name"], "StrictEquals")
        self.assertEqual(records[0]["payload_hex"], "")

    def test_unknown_short_opcode_is_preserved(self):
        records = decode_actions(bytes.fromhex("7e 00"))
        self.assertEqual(records[0]["name"], "Unknown_0x7e")
        self.assertEqual(records[0]["payload_hex"], "")

    def test_shop_relevant_opcodes_are_named_without_claiming_execution(self):
        raw = bytes.fromhex("4e 4f 52 53 88 0200 0000 00")
        records = decode_actions(raw)
        self.assertEqual([r["name"] for r in records],
                         ["GetMember", "SetMember", "CallMethod", "NewMethod", "ConstantPool", "End"])
        self.assertEqual(records[4]["payload_hex"], "0000")

    def test_constant_pool_decodes_counted_nul_strings(self):
        raw = bytes.fromhex("88 1300 0200 4e6f772e687000 4e6f772e6d6f6e657900 00")
        records = decode_actions(raw)
        self.assertEqual(records[0]["constant_pool"], ["Now.hp", "Now.money"])

    def test_push_string_rejects_invalid_utf8_without_replacement(self):
        raw = bytes.fromhex("96 04 00 00 ff 00 00")
        with self.assertRaisesRegex(ValueError, "invalid UTF-8 in ActionPush string"):
            decode_actions(raw)

    def test_constant_pool_rejects_invalid_utf8_without_replacement(self):
        raw = bytes.fromhex("88 04 00 01 00 ff 00 00")
        with self.assertRaisesRegex(ValueError, "invalid UTF-8 in ConstantPool string"):
            decode_actions(raw)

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
        with self.assertRaisesRegex(ValueError, "exceeds action-list"):
            decode_actions(bytes.fromhex("96 0500 00"))

    def test_missing_end_rejected(self):
        with self.assertRaisesRegex(ValueError, "no AVM1 End"):
            decode_actions(bytes.fromhex("17"))

    def test_define_function_body_is_recursively_decoded(self):
        import struct
        body = bytes.fromhex("17")
        payload = b"shop\0" + struct.pack("<H", 0) + struct.pack("<H", len(body)) + body
        action = b"\x9b" + struct.pack("<H", len(payload)) + payload + b"\x00"
        fn = decode_actions(action)[0]["function"]
        self.assertEqual(fn["name"], "shop")
        self.assertEqual([a["name"] for a in fn["actions"]], ["Pop"])

    def test_nested_define_function_is_recursively_decoded(self):
        import struct
        inner_body = bytes.fromhex("17")
        inner_payload = b"inner\0" + struct.pack("<H", 0) + struct.pack("<H", len(inner_body)) + inner_body
        inner = b"\x9b" + struct.pack("<H", len(inner_payload)) + inner_payload
        outer_payload = b"outer\0" + struct.pack("<H", 0) + struct.pack("<H", len(inner)) + inner
        outer = b"\x9b" + struct.pack("<H", len(outer_payload)) + outer_payload + b"\x00"
        fn = decode_actions(outer)[0]["function"]
        self.assertEqual(fn["actions"][0]["function"]["name"], "inner")
        self.assertEqual(fn["actions"][0]["function"]["actions"][0]["name"], "Pop")

    def test_define_function_nesting_limit_is_enforced(self):
        import struct
        body = bytes.fromhex("17")
        payload = b"f\0" + struct.pack("<H", 0) + struct.pack("<H", len(body)) + body
        action = b"\x9b" + struct.pack("<H", len(payload)) + payload + b"\x00"
        with self.assertRaisesRegex(ValueError, "nesting limit"):
            decode_actions(action, max_function_depth=0)

    def test_function_body_can_end_at_code_size_without_action_end(self):
        self.assertEqual([r["name"] for r in decode_actions(bytes.fromhex("17"), require_end=False)], ["Pop"])

    def test_function_body_still_rejects_bytes_after_action_end(self):
        with self.assertRaisesRegex(ValueError, "bytes remain"):
            decode_actions(bytes.fromhex("00 17"), require_end=False)

    def test_push_constant8_and_constant16_resolve_against_active_pool(self):
        raw = bytes.fromhex("88 1300 0200 4e6f772e687000 4e6f772e6d6f6e657900 96 0500 08 00 09 0100 00")
        values = decode_actions(raw)[1]["push_values"]
        self.assertEqual(values[0]["constant_value"], "Now.hp")
        self.assertEqual(values[1]["constant_value"], "Now.money")

    def test_push_constant_reference_out_of_range_is_rejected(self):
        raw = bytes.fromhex("88 0200 0000 96 0200 08 00 00")
        with self.assertRaisesRegex(ValueError, "constant index 0 out of range"):
            decode_actions(raw)


class DefineFunction2DecodeTests(unittest.TestCase):
    def test_define_function2_body_is_recursively_decoded(self):
        import struct
        body = bytes.fromhex("17")
        payload = (b"buy\0" + struct.pack("<H", 1) + bytes([2])
                   + struct.pack("<H", 0) + bytes([1]) + b"item\0"
                   + struct.pack("<H", len(body)) + body)
        action = b"\x8e" + struct.pack("<H", len(payload)) + payload + b"\x00"
        record = decode_actions(action)[0]
        self.assertEqual(record["name"], "DefineFunction2")
        self.assertEqual(record["function"]["parameters"], [{"register": 1, "name": "item"}])
        self.assertEqual([a["name"] for a in record["function"]["actions"]], ["Pop"])


class Avm1BranchResolutionTests(unittest.TestCase):
    def test_jump_and_if_targets_resolve_to_record_boundaries(self):
        # Jump/If end at byte 5; displacement +1 targets End at byte 6,
        # skipping the one-byte Pop at byte 5.
        for opcode, name in ((0x99, "Jump"), (0x9D, "If")):
            with self.subTest(opcode=opcode):
                raw = bytes([opcode, 2, 0, 1, 0, 0x17, 0x00])
                records = decode_actions(raw)
                self.assertEqual(records[0]["name"], name)
                self.assertEqual(records[0]["branch_displacement"], 1)
                self.assertEqual(records[0]["branch_target_offset"], 6)
                self.assertEqual(records[0]["branch_target_record_index"], 2)

    def test_branch_into_instruction_payload_is_rejected(self):
        # The branch record occupies bytes 0..4; offset 4 is its payload,
        # not an ActionRecord boundary.
        raw = bytes.fromhex("99 0200 ffff 00")
        with self.assertRaisesRegex(ValueError, "not an ActionRecord boundary"):
            decode_actions(raw)

    def test_branch_action_requires_exactly_two_payload_bytes(self):
        raw = bytes.fromhex("9d 0100 00 00")
        with self.assertRaisesRegex(ValueError, "exactly 2 bytes"):
            decode_actions(raw)


if __name__ == "__main__":
    unittest.main()

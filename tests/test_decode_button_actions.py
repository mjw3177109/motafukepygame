import struct
import subprocess
import sys
import unittest
import zlib

from tools.decode_button_actions import decode_button_condition_flags, decode_define_button2, extract


def define_button2_payload():
    # CharacterID 718; flags 0; ActionOffset 3; one-byte BUTTONRECORD terminator.
    # Final CondAction has size 0, condition flags 0x0200, then ActionPush(1 byte), End.
    actions = bytes([0x96, 1, 0, 0x01, 0x00])
    return struct.pack("<HBH", 718, 0, 3) + b"\x00" + struct.pack("<HH", 0, 0x0200) + actions


def fake_swf(payload, compressed=False):
    # RECT: Nbits=1, all four coordinates zero; 2 bytes, then frame metadata.
    body = bytes([0b00001000, 0]) + struct.pack("<HH", 100 * 256, 1)
    body += struct.pack("<H", (34 << 6) | len(payload)) + payload
    body += struct.pack("<H", 0)
    header = (b"CWS" if compressed else b"FWS") + bytes([6]) + struct.pack("<I", len(body) + 8)
    return header + (zlib.compress(body) if compressed else body)


class DefineButton2RawDecoderTests(unittest.TestCase):
    def test_decodes_cond_key_press_and_transition_bits(self):
        # Serialized BUTTONCONDACTION layout: key code in bits 15..9,
        # first eight mouse transitions in bits 7..0, final transition in bit 8.
        decoded = decode_button_condition_flags((2 << 9) | (1 << 7) | (1 << 8))
        self.assertEqual(decoded["key_code"], 2)
        self.assertEqual(decoded["key_name"], "right")
        self.assertTrue(decoded["transitions"]["idle_to_over_down"])
        self.assertTrue(decoded["transitions"]["over_down_to_idle"])
        self.assertFalse(decoded["transitions"]["out_down_to_idle"])
        self.assertEqual(decoded["key_event_semantics"], "special-key-code")

    def test_real_swf_button_flags_match_ffdec_keypress_exports(self):
        # Values are taken from the archived raw_button_actions.json for this
        # repository's original game.swf and cross-checked with FFDec exports.
        self.assertEqual(decode_button_condition_flags(0x1C00)["key_name"], "up")
        self.assertEqual(decode_button_condition_flags(0x1E00)["key_name"], "down")
        two = decode_button_condition_flags(0x6400)
        self.assertEqual(two["key_code"], ord("2"))
        self.assertEqual(two["key_name"], "2")
        self.assertEqual(two["key_event_semantics"], "shift-composite-character")

    def test_printable_cond_keypress_is_shift_composite_not_physical_key(self):
        decoded = decode_button_condition_flags(ord("a") << 9)
        self.assertEqual(decoded["key_code"], ord("a"))
        self.assertEqual(decoded["key_name"], "a")
        self.assertEqual(decoded["key_event_semantics"], "shift-composite-character")

    def test_zero_cond_keypress_means_no_key_activation(self):
        decoded = decode_button_condition_flags(0)
        self.assertIsNone(decoded["key_name"])
        self.assertEqual(decoded["key_event_semantics"], "no-key")

    def test_decodes_direction_key_codes_from_swf_spec(self):
        for code, name in ((1, "left"), (2, "right"), (14, "up"), (15, "down")):
            with self.subTest(code=code):
                self.assertEqual(decode_button_condition_flags(code << 9)["key_name"], name)

    def test_rejects_invalid_condition_flag_values(self):
        for value in (-1, 0x10000, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode_button_condition_flags(value)
    def test_extracts_exact_action_bytes_and_opcode_boundaries(self):
        report = extract(fake_swf(define_button2_payload()))
        self.assertEqual(report["define_button2_count"], 1)
        button = report["buttons"][0]
        self.assertEqual(button["character_id"], 718)
        condition = button["conditions"][0]
        self.assertEqual(condition["condition_flags"], 0x0200)
        self.assertEqual(condition["action_hex"], "9601000100")
        self.assertEqual([r["opcode"] for r in condition["records"]], [0x96, 0])
        self.assertFalse(report["semantic_interpretation"])

    def test_cws_and_fws_have_identical_button_records(self):
        payload = define_button2_payload()
        a = extract(fake_swf(payload, False))
        b = extract(fake_swf(payload, True))
        self.assertEqual(a["buttons"], b["buttons"])

    def test_rejects_action_offset_outside_tag(self):
        payload = struct.pack("<HBH", 718, 0, 0xFFFF) + b"\x00"
        with self.assertRaisesRegex(ValueError, "ActionOffset"):
            decode_define_button2(payload)

    def test_rejects_action_record_without_end(self):
        payload = struct.pack("<HBH", 718, 0, 3) + b"\x00" + struct.pack("<HH", 0, 0) + b"\x04"
        with self.assertRaisesRegex(ValueError, "no End"):
            decode_define_button2(payload)

    def test_rejects_long_action_past_condition_boundary(self):
        payload = struct.pack("<HBH", 718, 0, 3) + b"\x00" + struct.pack("<HH", 0, 0) + bytes([0x96, 8, 0, 1])
        with self.assertRaisesRegex(ValueError, "exceeds condition block"):
            decode_define_button2(payload)


    def test_resolves_forward_action_jump_to_end_boundary(self):
        from tools.decode_button_actions import decode_action_records
        records = decode_action_records(bytes([0x99, 2, 0, 0, 0, 0]))
        self.assertEqual(records[0]["name"], "ActionJump")
        self.assertEqual(records[0]["branch_displacement"], 0)
        self.assertEqual(records[0]["branch_target_offset"], 5)
        self.assertEqual(records[0]["branch_target_record_index"], 1)

    def test_resolves_backward_action_if_to_prior_record(self):
        from tools.decode_button_actions import decode_action_records
        records = decode_action_records(bytes([0x04, 0x9D, 2, 0, 0xFA, 0xFF, 0]))
        self.assertEqual(records[1]["name"], "ActionIf")
        self.assertEqual(records[1]["branch_displacement"], -6)
        self.assertEqual(records[1]["branch_target_offset"], 0)
        self.assertEqual(records[1]["branch_target_record_index"], 0)

    def test_direct_script_import_path_can_load_shared_decoder(self):
        # The SWF audit workflow invokes this file as a script, so sys.path[0]
        # is tools/ rather than the repository root.
        code = (
            "import sys; sys.path.insert(0, 'tools'); "
            "from decode_button_actions import decode_action_records; "
            "assert decode_action_records(bytes([0]))[0]['name'] == 'End'"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_branch_target_inside_action_record(self):
        from tools.decode_button_actions import decode_action_records
        with self.assertRaisesRegex(ValueError, "not an ActionRecord boundary"):
            decode_action_records(bytes([0x99, 2, 0, 0xFF, 0xFF, 0]))


    def test_all_condition_flag_bits_are_independent(self):
        # Exhaustively verify the serialized UI16 bit layout: bits 9..15
        # encode CondKeyPress, bit 8 is OverDownToIdle, bits 0..7
        # encode the eight remaining mouse transitions.
        transition_by_bit = {
            0: "idle_to_over_up",
            1: "over_up_to_idle",
            2: "over_up_to_over_down",
            3: "over_down_to_over_up",
            4: "over_down_to_out_down",
            5: "out_down_to_over_down",
            6: "out_down_to_idle",
            7: "idle_to_over_down",
            8: "over_down_to_idle",
        }
        for bit in range(16):
            with self.subTest(bit=bit):
                decoded = decode_button_condition_flags(1 << bit)
                if bit >= 9:
                    self.assertEqual(decoded["key_code"], 1 << (bit - 9))
                    self.assertFalse(any(decoded["transitions"].values()))
                else:
                    self.assertEqual(decoded["key_code"], 0)
                    active = [name for name, enabled in decoded["transitions"].items() if enabled]
                    self.assertEqual(active, [transition_by_bit[bit]])


if __name__ == "__main__":
    unittest.main()

import struct
import unittest
import zlib

from tools.decode_button_actions import decode_define_button2, extract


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


if __name__ == "__main__":
    unittest.main()

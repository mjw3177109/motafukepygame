import hashlib
import unittest

from tools.parse_avm1_action_records import parse_action_records


class AVM1ActionRecordTests(unittest.TestCase):
    def test_short_actions_and_end_have_exact_offsets(self):
        # 0x17 and 0x18 are short actions; 0x00 is the sole ActionEnd.
        records = parse_action_records(bytes.fromhex("171800"))
        self.assertEqual([r["opcode"] for r in records], [0x17, 0x18, 0])
        self.assertEqual([r["action_offset"] for r in records], [0, 1, 2])
        self.assertEqual(records[-1]["name"], "ActionEnd")

    def test_long_action_preserves_payload_and_digest(self):
        payload = bytes.fromhex("96010017")
        records = parse_action_records(b"\x96" + len(payload).to_bytes(2, "little") + payload + b"\x00")
        action = records[0]
        self.assertEqual(action["action_offset"], 0)
        self.assertEqual(action["payload_offset"], 3)
        self.assertEqual(action["payload_length"], len(payload))
        self.assertEqual(action["payload_hex"], payload.hex())
        self.assertEqual(action["payload_sha256"], hashlib.sha256(payload).hexdigest())

    def test_rejects_truncated_length_and_payload(self):
        with self.assertRaisesRegex(ValueError, "truncated action length"):
            parse_action_records(b"\x96\x01")
        with self.assertRaisesRegex(ValueError, "exceeds stream"):
            parse_action_records(b"\x96\x03\x00\x17\x00")

    def test_rejects_missing_end_and_trailing_bytes(self):
        with self.assertRaisesRegex(ValueError, "missing ActionEnd"):
            parse_action_records(b"\x17")
        with self.assertRaisesRegex(ValueError, "bytes after ActionEnd"):
            parse_action_records(b"\x00\x17")

    def test_rejects_non_bytes_input(self):
        with self.assertRaisesRegex(TypeError, "must be bytes"):
            parse_action_records(bytearray())


if __name__ == "__main__":
    unittest.main()

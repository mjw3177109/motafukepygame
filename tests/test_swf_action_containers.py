import hashlib
import unittest

from tools.parse_swf_action_containers import parse_do_init_action


class DoInitActionContainerTests(unittest.TestCase):
    def test_separates_sprite_id_and_preserves_action_stream(self):
        actions = bytes.fromhex("171800")
        payload = (0x1234).to_bytes(2, "little") + actions
        result = parse_do_init_action(payload)
        self.assertEqual(result["sprite_id"], 0x1234)
        self.assertEqual(result["sprite_id_offset"], 0)
        self.assertEqual(result["action_stream_offset"], 2)
        self.assertEqual(result["action_stream_length"], 3)
        self.assertEqual(result["action_stream_hex"], "171800")
        self.assertEqual(result["action_stream_sha256"], hashlib.sha256(actions).hexdigest())
        self.assertEqual([item["opcode"] for item in result["actions"]], [0x17, 0x18, 0])

    def test_sprite_id_zero_is_valid(self):
        result = parse_do_init_action(b"\x00\x00\x00")
        self.assertEqual(result["sprite_id"], 0)
        self.assertEqual(len(result["actions"]), 1)

    def test_rejects_truncated_sprite_id_or_missing_action_end(self):
        with self.assertRaisesRegex(ValueError, "SpriteId and ActionEnd"):
            parse_do_init_action(b"\x01\x00")
        with self.assertRaisesRegex(ValueError, "missing ActionEnd"):
            parse_do_init_action(b"\x01\x00\x17")

    def test_rejects_malformed_action_stream(self):
        with self.assertRaisesRegex(ValueError, "bytes after ActionEnd"):
            parse_do_init_action(b"\x01\x00\x00\x17")

    def test_rejects_non_bytes_payload(self):
        with self.assertRaisesRegex(TypeError, "must be bytes"):
            parse_do_init_action(bytearray(b"\x01\x00\x00"))


if __name__ == "__main__":
    unittest.main()

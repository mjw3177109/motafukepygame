import hashlib
import struct
import unittest
import zlib

from tools.build_original_action_inventory import inventory


def tag(code, payload=b""):
    length = len(payload)
    header = (code << 6) | (length if length < 63 else 63)
    return struct.pack("<H", header) + (struct.pack("<I", length) if length >= 63 else b"") + payload


def make_swf(tags, compressed=False):
    # RECT: Nbits=1 plus four one-bit coordinates (2 bytes), then frame metadata.
    body = b"\\x08\\x00\\x00\\x00\\x00\\x00" + tags
    raw = b"FWS" + bytes([6]) + struct.pack("<I", len(body) + 8) + body
    return b"CWS" + raw[3:8] + zlib.compress(body) if compressed else raw


class ActionInventoryTests(unittest.TestCase):
    def test_root_action_has_source_offset_and_digest(self):
        payload = bytes.fromhex("96010017")
        record = inventory(make_swf(tag(12, payload) + tag(0)))["records"][0]
        self.assertEqual(record["tag_name"], "DoAction")
        self.assertEqual(record["container"], "root")
        self.assertEqual(record["frame"], 0)
        self.assertEqual(record["payload_length"], len(payload))
        self.assertEqual(record["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(record["payload_hex"], payload.hex())

    def test_nested_sprite_action_is_scoped(self):
        nested = tag(12, b"\\x17") + tag(0)
        sprite = struct.pack("<HH", 671, 1) + nested
        record = inventory(make_swf(tag(39, sprite) + tag(0)))["records"][0]
        self.assertEqual(record["container"], "root/sprite:671")

    def test_cws_and_doinitaction(self):
        payload = struct.pack("<H", 7) + b"\\x17"
        record = inventory(make_swf(tag(59, payload) + tag(0), compressed=True))["records"][0]
        self.assertEqual(record["tag_name"], "DoInitAction")
        self.assertEqual(record["payload_hex"], payload.hex())

    def test_definebutton2_is_indexed_without_interpreting_payload(self):
        record = inventory(make_swf(tag(34, b"\\x01\\x00\\x00") + tag(0)))["records"][0]
        self.assertEqual(record["tag_name"], "DefineButton2")
        self.assertNotIn("payload_hex", record)

    def test_rejects_truncated_tag(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            inventory(make_swf(b"\\x01"))

    def test_rejects_declared_length_mismatch(self):
        raw = make_swf(tag(0))
        with self.assertRaisesRegex(ValueError, "declared length"):
            inventory(raw[:4] + struct.pack("<I", 999) + raw[8:])


if __name__ == "__main__":
    unittest.main()

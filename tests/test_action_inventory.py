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
    body = b"\x08\x00\x00\x00\x00\x00" + tags
    raw = b"FWS" + bytes([6]) + struct.pack("<I", len(body) + 8) + body
    return b"CWS" + raw[3:8] + zlib.compress(body) if compressed else raw


class ActionInventoryTests(unittest.TestCase):
    def test_root_action_has_source_offset_and_digest(self):
        payload = bytes.fromhex("96010017")
        record = inventory(make_swf(tag(12, payload) + tag(0)))["records"][0]
        self.assertEqual(record["tag_name"], "DoAction")
        self.assertEqual(record["container"], "root")
        self.assertEqual(record["frame"], 1)
        self.assertEqual(record["offset_space"], "decompressed_swf_body")
        self.assertEqual(record["payload_length"], len(payload))
        self.assertEqual(record["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(record["payload_hex"], payload.hex())

    def test_nested_sprite_action_starts_at_frame_one(self):
        nested = tag(12, b"\x17") + tag(1) + tag(12, b"\x18") + tag(0)
        sprite = struct.pack("<HH", 671, 2) + nested
        records = inventory(make_swf(tag(39, sprite) + tag(0)))["records"]
        self.assertEqual([r["frame"] for r in records], [1, 2])
        self.assertEqual([r["container"] for r in records],
                         ["root/sprite:671", "root/sprite:671"])

    def test_cws_and_doinitaction(self):
        payload = struct.pack("<H", 7) + b"\x17"
        result = inventory(make_swf(tag(59, payload) + tag(0), compressed=True))
        record = result["records"][0]
        self.assertEqual(record["tag_name"], "DoInitAction")
        self.assertEqual(record["payload_hex"], payload.hex())
        self.assertEqual(result["offset_space"], "decompressed_swf_body")

    def test_definebutton2_is_indexed_without_interpreting_payload(self):
        record = inventory(make_swf(tag(34, b"\x01\x00\x00") + tag(0)))["records"][0]
        self.assertEqual(record["tag_name"], "DefineButton2")
        self.assertNotIn("payload_hex", record)

    def test_rejects_truncated_tag(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            inventory(make_swf(b"\x01"))

    def test_rejects_declared_length_mismatch(self):
        raw = make_swf(tag(0))
        with self.assertRaisesRegex(ValueError, "declared length"):
            inventory(raw[:4] + struct.pack("<I", 999) + raw[8:])


if __name__ == "__main__":
    unittest.main()

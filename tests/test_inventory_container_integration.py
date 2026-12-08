import hashlib
import struct
import unittest
import zlib

from tools.build_original_action_inventory import inventory
from tools.decode_inventory_action_containers import decode_inventory


def tag(code, payload=b""):
    length = len(payload)
    header = (code << 6) | (length if length < 63 else 63)
    return struct.pack("<H", header) + (struct.pack("<I", length) if length >= 63 else b"") + payload


def make_swf(tags):
    body = b"\\x08\\x00\\x00\\x00\\x00\\x00" + tags
    return b"FWS\\x06" + struct.pack("<I", len(body) + 8) + body


class InventoryContainerIntegrationTests(unittest.TestCase):
    def test_joins_real_inventory_record_and_preserves_source_coordinates(self):
        action_stream = bytes.fromhex("171800")
        payload = struct.pack("<H", 671) + action_stream
        source = inventory(make_swf(tag(59, payload) + tag(0)))
        result = decode_inventory(source)

        self.assertEqual(result["decoded_count"], 1)
        self.assertFalse(result["semantic_execution"])
        item = result["records"][0]
        self.assertEqual(item["source"]["offset_space"], "decompressed_swf_body")
        self.assertEqual(item["source"]["payload_length"], len(payload))
        self.assertEqual(item["source"]["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(item["parsed"]["sprite_id"], 671)
        self.assertEqual(item["parsed"]["offset_spaces"]["actions"], "action_stream")
        self.assertEqual([a["opcode"] for a in item["parsed"]["actions"]], [0x17, 0x18, 0])

    def test_ignores_other_action_tags_without_reinterpreting_them(self):
        source = inventory(make_swf(tag(12, b"\\x00") + tag(0)))
        result = decode_inventory(source)
        self.assertEqual(result["decoded_count"], 0)
        self.assertEqual(result["records"], [])

    def test_fails_closed_when_doinitaction_payload_was_not_preserved(self):
        source = {"records": [{"tag_name": "DoInitAction"}]}
        with self.assertRaisesRegex(ValueError, "missing payload_hex"):
            decode_inventory(source)


if __name__ == "__main__":
    unittest.main()

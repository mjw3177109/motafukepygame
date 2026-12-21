from __future__ import annotations

import struct
import unittest
from pathlib import Path

from scripts.swf_definesprite import parse_swf
from scripts.swf_remove_object import RemoveObjectFormatError, decode_remove_object


class RemoveObjectTests(unittest.TestCase):
    def test_decodes_character_id_and_depth(self):
        self.assertEqual(
            decode_remove_object(struct.pack("<HH", 491, 7)),
            {"character_id": 491, "depth": 7},
        )

    def test_rejects_non_four_byte_payloads(self):
        for payload in (b"", b"\x01", b"\x01\x00\x02", b"\x01\x00\x02\x00\x00"):
            with self.subTest(payload=payload):
                with self.assertRaises(RemoveObjectFormatError):
                    decode_remove_object(payload)

    def test_rejects_zero_character_or_depth(self):
        for payload in (struct.pack("<HH", 0, 1), struct.pack("<HH", 1, 0)):
            with self.subTest(payload=payload):
                with self.assertRaises(RemoveObjectFormatError):
                    decode_remove_object(payload)

    def test_original_swf_remove_object_records_are_well_formed(self):
        swf = Path(__file__).resolve().parents[1] / "game.swf"
        parsed = parse_swf(swf.read_bytes())
        records = [
            tag
            for sprite in parsed["sprites"]
            for tag in sprite["tags"]
            if tag["code"] == 5
        ]
        for tag in records:
            decoded = decode_remove_object(bytes.fromhex(tag["payload_hex"]))
            self.assertGreater(decoded["character_id"], 0)
            self.assertGreater(decoded["depth"], 0)


if __name__ == "__main__":
    unittest.main()

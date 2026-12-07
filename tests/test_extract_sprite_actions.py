import hashlib
import struct
import unittest
import zlib

from tools.extract_sprite_actions import extract, find_sprite_frame_actions, swf_body


def tag(code, payload=b""):
    length = len(payload)
    if length < 63:
        return struct.pack("<H", (code << 6) | length) + payload
    return struct.pack("<H", (code << 6) | 63) + struct.pack("<I", length) + payload


def fixture(compressed=False):
    # RECT: five zero bits (Nbits=0 is invalid); use Nbits=1 and 4 signed zero fields.
    rect = bytes([0b00001000, 0])  # Nbits=1, remaining bits padded
    frame_header = struct.pack("<HH", 24 * 256, 1)
    action = bytes([0x96, 0x00, 0x00, 0x00])  # ActionPush, zero-length payload; ActionEnd
    sprite_tags = tag(12, action) + tag(1) + tag(12, b"\x96\x00\x00\x00") + tag(0)
    sprite = struct.pack("<HH", 671, 2) + sprite_tags
    body = rect + frame_header + tag(39, sprite) + tag(0)
    if compressed:
        return b"CWS" + bytes([10]) + struct.pack("<I", len(body) + 8) + zlib.compress(body)
    return b"FWS" + bytes([10]) + struct.pack("<I", len(body) + 8) + body


class SpriteActionExtractionTests(unittest.TestCase):
    def test_extracts_requested_frame_and_exact_action_bytes(self):
        report = extract(fixture(), 671, 2)
        item = report["actions"][0]
        self.assertEqual(item["action_hex"], "96000000")
        self.assertEqual(item["payload_length"], 4)
        self.assertEqual(item["action_sha256"], hashlib.sha256(bytes.fromhex("96000000")).hexdigest())
        self.assertFalse(report["semantic_interpretation"])

    def test_supports_cws_without_changing_action_bytes(self):
        plain = extract(fixture(), 671, 2)
        compressed = extract(fixture(True), 671, 2)
        self.assertEqual(plain["actions"][0]["action_hex"], compressed["actions"][0]["action_hex"])
        self.assertEqual(plain["actions"][0]["action_sha256"], compressed["actions"][0]["action_sha256"])

    def test_rejects_missing_sprite_and_frame(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            extract(fixture(), 999, 1)
        with self.assertRaisesRegex(ValueError, "declares only"):
            extract(fixture(), 671, 3)

    def test_cli_output_is_valid_json_with_real_trailing_newline(self):
        import contextlib
        import io
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from tools.extract_sprite_actions import main

        with tempfile.TemporaryDirectory() as tmp:
            swf = Path(tmp) / "fixture.swf"
            output = Path(tmp) / "report.json"
            swf.write_bytes(fixture())
            with patch("sys.argv", ["extract_sprite_actions", str(swf),
                                    "--sprite-id", "671", "--frame", "2",
                                    "--output", str(output)]):
                with contextlib.redirect_stdout(io.StringIO()):
                    main()
            rendered = output.read_text(encoding="utf-8")
            self.assertTrue(rendered.endswith("\\n"))
            parsed = json.loads(rendered)
            self.assertEqual(parsed["actions"][0]["action_hex"], "96000000")

    def test_rejects_truncated_nested_tag(self):
        body = bytes([0b00001000, 0]) + struct.pack("<HH", 24 * 256, 1) + tag(39, struct.pack("<HH", 671, 1) + b"\xff")
        with self.assertRaises(ValueError):
            find_sprite_frame_actions(body, 671, 1)


if __name__ == "__main__":
    unittest.main()

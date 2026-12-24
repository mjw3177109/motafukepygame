import unittest
from pathlib import Path

from scripts.swf_definesprite import SwfFormatError, parse_swf
from scripts.swf_place_object2 import decode_place_object2_fields
from test_swf_clip_actions import ClipActionsTests  # Reuse the focused parser cases in this existing PR gate.


class PlaceObject2FieldTests(unittest.TestCase):
    def test_decodes_ratio_name_and_clip_depth_in_specified_order(self):
        # HasCharacter | HasRatio | HasName | HasClipDepth
        payload = bytes([0x72]) + b"\x03\x00" + b"\x29\x00" + b"\x34\x12" + b"hero\x00" + b"\x08\x00"
        result = decode_place_object2_fields(payload)
        self.assertEqual(result["character_id"], 41)
        self.assertEqual(result["depth"], 3)
        self.assertEqual(result["ratio"], 0x1234)
        self.assertEqual(result["name"], "hero")
        self.assertEqual(result["clip_depth"], 8)
        self.assertIsNone(result["clip_actions_raw_hex"])
        self.assertEqual(result["bytes_consumed"], len(payload))

    def test_decodes_matrix_and_cxform_before_optional_fields(self):
        # HasMatrix | HasColorTransform | HasRatio; identity MATRIX/CXFORM.
        payload = bytes([0x1C]) + b"\x03\x00" + b"\x00" + b"\x00" + b"\x09\x00"
        result = decode_place_object2_fields(payload)
        self.assertEqual(result["matrix"]["scale_x_fixed"], 65536)
        self.assertEqual(result["color_transform"]["multipliers_fixed8"], [256, 256, 256, 256])
        self.assertEqual(result["ratio"], 9)

    def test_decodes_clip_actions_container_and_preserves_action_bytes(self):
        # SWF 6: Reserved, AllEventFlags=Load, one Load record, zero record sentinel, zero end flag.
        clip_actions = (
            b"\x00\x00" + b"\x01\x00\x00\x00" +
            b"\x01\x00\x00\x00" + b"\x02\x00\x00\x00" +
            b"\x04\x00" + b"\x00\x00\x00\x00" +
            b"\x00\x00\x00\x00"
        )
        payload = bytes([0x80]) + b"\x03\x00" + clip_actions
        result = decode_place_object2_fields(payload, swf_version=6)
        self.assertEqual(result["clip_actions_raw_hex"], clip_actions.hex())
        self.assertEqual(result["clip_actions"]["all_event_flags"], 1)
        self.assertEqual(result["clip_actions"]["records"][0]["actions_hex"], "0400")
        self.assertTrue(result["clip_actions_decoded"])
        self.assertEqual(result["bytes_consumed"], len(payload))

    def test_rejects_truncated_ratio(self):
        with self.assertRaisesRegex(SwfFormatError, "truncated UI16"):
            decode_place_object2_fields(bytes([0x10]) + b"\x03\x00" + b"\x01")

    def test_rejects_name_without_null_terminator(self):
        with self.assertRaisesRegex(SwfFormatError, "null terminator"):
            decode_place_object2_fields(bytes([0x20]) + b"\x03\x00" + b"unterminated")

    def test_rejects_truncated_clip_depth(self):
        with self.assertRaisesRegex(SwfFormatError, "truncated UI16"):
            decode_place_object2_fields(bytes([0x40]) + b"\x03\x00" + b"\x01")

    def test_rejects_unexplained_trailing_bytes(self):
        with self.assertRaisesRegex(SwfFormatError, "unexplained trailing bytes"):
            decode_place_object2_fields(bytes([0x00]) + b"\x03\x00" + b"\x00")

    def test_rejects_zero_depth(self):
        with self.assertRaisesRegex(SwfFormatError, "Depth must be non-zero"):
            decode_place_object2_fields(bytes([0x00]) + b"\x00\x00")


class OriginalSwfPlaceObject2Tests(unittest.TestCase):
    def test_all_original_swf_placeobject2_tags_are_bounded_and_decodable(self):
        root = Path(__file__).resolve().parents[1]
        swf_path = root / "game.swf"
        self.assertTrue(swf_path.is_file(), "original game.swf must be present in repository checkout")
        parsed = parse_swf(swf_path.read_bytes())
        tag_sets = [parsed["top_level_tags"]]
        tag_sets.extend(sprite["tags"] for sprite in parsed["sprites"])

        samples = []
        for tags in tag_sets:
            for tag in tags:
                if tag["code"] == 26:
                    samples.append((tag["offset"], bytes.fromhex(tag["payload_hex"])))

        self.assertGreater(len(samples), 0, "original game.swf must contain PlaceObject2 samples")
        for source_offset, payload in samples:
            with self.subTest(source_offset=source_offset):
                try:
                    decoded = decode_place_object2_fields(payload, swf_version=parsed["version"])
                except Exception as exc:
                    self.fail(f"source_offset={source_offset} payload_hex={payload.hex()} error={exc}")
                self.assertEqual(decoded["bytes_consumed"], len(payload))


if __name__ == "__main__":
    unittest.main()

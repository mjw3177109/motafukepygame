import struct
import unittest

from scripts.swf_character_index import (
    CharacterIndexError, build_character_index,
)


def tag(code, payload=b""):
    return struct.pack("<H", (code << 6) | len(payload)) + payload


def minimal_swf(tags):
    body = bytes([8, 0]) + struct.pack("<HH", 24 * 256, 1) + tags + tag(1) + tag(0)
    return b"FWS" + bytes([10]) + struct.pack("<I", 8 + len(body)) + body


class CharacterIndexTests(unittest.TestCase):
    def test_indexes_definition_and_place_object2_reference_with_offsets(self):
        from scripts.swf_definesprite import parse_swf
        movie = minimal_swf(tag(2, struct.pack("<H", 41) + b"shape"))
        result = build_character_index(parse_swf(movie))
        self.assertEqual(result["definition_count"], 1)
        self.assertEqual(result["reference_count"], 0)
        self.assertEqual(result["definitions"]["41"]["tag_name"], "DefineShape")
        self.assertEqual(result["definitions"]["41"]["source_offset"], 14)

    def test_detects_unresolved_place_object2_character_reference(self):
        from scripts.swf_definesprite import parse_swf
        place = tag(26, bytes([2]) + struct.pack("<HH", 3, 999))
        result = build_character_index(parse_swf(minimal_swf(place)))
        self.assertEqual(len(result["unresolved_references"]), 1)
        self.assertEqual(result["unresolved_references"][0]["character_id"], 999)
        self.assertEqual(result["unresolved_references"][0]["payload_length"], 5)

    def test_indexes_define_video_stream_character_id(self):
        result = build_character_index({"top_level_tags": [{
            "code": 60, "payload_hex": "2a00010040002000000002",
            "offset": 100, "payload_offset": 102, "length": 11,
        }], "sprites": []})
        self.assertEqual(result["definition_count"], 1)
        self.assertEqual(result["definitions"]["42"]["tag_name"], "DefineVideoStream")
        self.assertEqual(result["definitions"]["42"]["source_offset"], 100)

    def test_reports_unsupported_placement_tags_with_source_locations(self):
        parsed = {
            "top_level_tags": [
                {"code": 70, "payload_hex": "00000000", "offset": 130,
                 "payload_offset": 136, "length": 4},
            ],
            "sprites": [{
                "path": [491],
                "tags": [{"code": 70, "payload_hex": "00000000", "offset": 900,
                          "payload_offset": 906, "length": 4}],
            }],
        }
        records = build_character_index(parsed)["unsupported_placement_tags"]
        self.assertEqual(
            [(item["tag_name"], item["source_offset"], item["timeline_path"])
             for item in records],
            [("PlaceObject3", 130, []), ("PlaceObject3", 900, [491])],
        )
        self.assertEqual(records[0]["payload_offset"], 136)

    def test_rejects_zero_character_id_definition(self):
        with self.assertRaisesRegex(CharacterIndexError, "CharacterID 0"):
            build_character_index({"top_level_tags": [{
                "code": 2, "payload_hex": "0000", "offset": 12,
                "payload_offset": 14, "length": 2,
            }], "sprites": []})

    def test_rejects_duplicate_character_id_definitions(self):
        with self.assertRaisesRegex(CharacterIndexError, "duplicate CharacterID"):
            build_character_index({"top_level_tags": [
                {"code": 2, "payload_hex": "2900", "offset": 10, "payload_offset": 12, "length": 2},
                {"code": 22, "payload_hex": "2900", "offset": 20, "payload_offset": 22, "length": 2},
            ], "sprites": []})

    def test_original_swf_character_references_resolve(self):
        from pathlib import Path
        from scripts.swf_definesprite import parse_swf
        source = Path(__file__).resolve().parents[1] / "game.swf"
        index = build_character_index(parse_swf(source.read_bytes()))
        self.assertGreater(index["definition_count"], 0)
        self.assertGreater(index["reference_count"], 0)
        self.assertEqual(index["unresolved_references"], [])
        self.assertIsInstance(index["unsupported_placement_tags"], list)

    def test_decodes_place_object_character_depth_and_matrix_reference(self):
        from scripts.swf_definesprite import parse_swf
        shape = tag(2, struct.pack("<H", 41) + b"shape")
        placement = tag(4, struct.pack("<HH", 41, 3) + bytes([0]))
        result = build_character_index(parse_swf(minimal_swf(shape + placement)))
        self.assertEqual(result["reference_count"], 1)
        reference = result["references"][0]
        self.assertEqual(reference["character_id"], 41)
        self.assertEqual(reference["depth"], 3)
        self.assertEqual(reference["tag_code"], 4)
        self.assertEqual(reference["payload_length"], 5)
        self.assertEqual(reference["matrix"]["scale_x_fixed"], 65536)
        self.assertEqual(reference["matrix"]["translate_x_twips"], 0)
        self.assertEqual(result["unresolved_references"], [])

    def test_place_object_decodes_optional_cxform(self):
        from scripts.swf_place_object import decode_place_object

        def pack_bits(values):
            bit_string = "".join(format(value, f"0{width}b") for value, width in values)
            bit_string += "0" * ((8 - len(bit_string) % 8) % 8)
            return int(bit_string, 2).to_bytes(len(bit_string) // 8, "big")

        def signed(value, width):
            return value if value >= 0 else (1 << width) + value

        # HasAdd=1, HasMult=1, Nbits=5; then RGB multipliers and additions.
        fields = [(1, 1), (1, 1), (5, 4)]
        fields += [(signed(v, 5), 5) for v in (1, -2, 3, -1, 2, -3)]
        cxform = pack_bits(fields)
        payload = struct.pack("<HH", 41, 3) + bytes([0]) + cxform
        decoded = decode_place_object(payload)
        self.assertEqual(decoded["color_transform"]["multipliers_fixed8"], [1, -2, 3])
        self.assertEqual(decoded["color_transform"]["additive_terms"], [-1, 2, -3])
        self.assertEqual(decoded["color_transform"]["bytes_consumed"], len(cxform))
        self.assertEqual(decoded["remaining_payload_hex"], "")

    def test_place_object_cxform_without_terms_uses_identity_defaults(self):
        from scripts.swf_place_object import decode_place_object
        payload = struct.pack("<HH", 41, 3) + bytes([0, 0])
        decoded = decode_place_object(payload)
        transform = decoded["color_transform"]
        self.assertFalse(transform["has_add_terms"])
        self.assertFalse(transform["has_mult_terms"])
        self.assertEqual(transform["multipliers_fixed8"], [256, 256, 256])
        self.assertEqual(transform["additive_terms"], [0, 0, 0])
        self.assertEqual(transform["bytes_consumed"], 1)

    def test_place_object_rejects_truncated_cxform_terms(self):
        from scripts.swf_definesprite import SwfFormatError
        from scripts.swf_place_object import decode_place_object
        # HasAddTerms=1, HasMultTerms=0, Nbits=15: 45 channel bits are absent.
        payload = struct.pack("<HH", 41, 3) + bytes([0, 0x9E])
        with self.assertRaisesRegex(SwfFormatError, "truncated bit-packed field"):
            decode_place_object(payload)
    def test_place_object_rejects_unexplained_trailing_bytes(self):
        from scripts.swf_definesprite import SwfFormatError
        from scripts.swf_place_object import decode_place_object
        with self.assertRaisesRegex(SwfFormatError, "unexplained trailing bytes"):
            decode_place_object(struct.pack("<HH", 41, 3) + bytes([0, 0, 0]))

    def test_place_object_rejects_zero_depth(self):
        from scripts.swf_definesprite import SwfFormatError
        from scripts.swf_place_object import decode_place_object
        with self.assertRaisesRegex(SwfFormatError, "Depth must be non-zero"):
            decode_place_object(struct.pack("<HH", 41, 0) + bytes([0]))


if __name__ == "__main__":
    unittest.main()

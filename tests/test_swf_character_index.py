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
                {"code": 4, "payload_hex": "000000", "offset": 120,
                 "payload_offset": 122, "length": 3},
                {"code": 70, "payload_hex": "00000000", "offset": 130,
                 "payload_offset": 136, "length": 4},
            ],
            "sprites": [{
                "path": [491],
                "tags": [{"code": 4, "payload_hex": "000000", "offset": 900,
                          "payload_offset": 902, "length": 3}],
            }],
        }
        records = build_character_index(parsed)["unsupported_placement_tags"]
        self.assertEqual(
            [(item["tag_name"], item["source_offset"], item["timeline_path"])
             for item in records],
            [("PlaceObject", 120, []), ("PlaceObject3", 130, []),
             ("PlaceObject", 900, [491])],
        )
        self.assertEqual(records[1]["payload_offset"], 136)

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


if __name__ == "__main__":
    unittest.main()

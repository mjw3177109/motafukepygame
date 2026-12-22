import struct
import unittest
import zlib

from scripts.swf_definesprite import (
    SwfFormatError, decode_matrix, decode_place_object2, decode_place_object2_matrix, parse_swf,
)


def tag(code, payload=b""):
    size = len(payload)
    if size < 63:
        return struct.pack("<H", (code << 6) | size) + payload
    return struct.pack("<HI", (code << 6) | 63, size) + payload


def fixture(signature=b"FWS", *, malformed=False):
    # RECT with Nbits=1 and all four coordinates zero occupies two bytes.
    movie_header = b"\x08\x00" + struct.pack("<HH", 24 * 256, 1)
    place_object2 = tag(26, b"\x02" + struct.pack("<HH", 1, 7) + b"matrix")
    action_bytes = b"\x96\x02\x00\x01\x02"  # opaque DoAction payload
    nested = place_object2 + tag(12, action_bytes) + tag(1) + tag(1) + tag(0)
    sprite = struct.pack("<HH", 491, 2) + nested
    body = movie_header + tag(39, sprite) + tag(1) + tag(0)
    full = b"FWS" + bytes([10]) + struct.pack("<I", 8 + len(body)) + body
    if malformed:
        full = full[:-1]
    if signature == b"CWS":
        return b"CWS" + full[3:8] + zlib.compress(full[8:])
    return full


class DefineSpriteParserTests(unittest.TestCase):
    def test_reads_nested_timeline_and_preserves_raw_action_payload(self):
        result = parse_swf(fixture())
        self.assertEqual(result["signature"], "FWS")
        self.assertEqual(result["frame_count"], 1)
        self.assertEqual(len(result["sprites"]), 1)
        sprite = result["sprites"][0]
        self.assertEqual(sprite["character_id"], 491)
        self.assertEqual(sprite["declared_frame_count"], 2)
        self.assertEqual(sprite["observed_showframe_count"], 2)
        action = next(item for item in sprite["tags"] if item["code"] == 12)
        self.assertEqual(action["payload_hex"], "9602000102")
        self.assertEqual(action["frame_index"], 0)

    def test_decodes_place_object2_fixed_header_and_preserves_variable_tail(self):
        decoded = decode_place_object2(b"\x02" + struct.pack("<HH", 1, 491) + b"matrix")
        self.assertTrue(decoded["has_character"])
        self.assertFalse(decoded["move"])
        self.assertEqual(decoded["depth"], 1)
        self.assertEqual(decoded["character_id"], 491)
        self.assertEqual(decoded["remaining_payload_hex"], b"matrix".hex())

    def test_decodes_move_only_place_object2(self):
        decoded = decode_place_object2(b"\x01" + struct.pack("<H", 7) + b"opaque")
        self.assertTrue(decoded["move"])
        self.assertFalse(decoded["has_character"])
        self.assertIsNone(decoded["character_id"])
        self.assertEqual(decoded["depth"], 7)

    def test_rejects_truncated_place_object2_header(self):
        with self.assertRaises(SwfFormatError):
            decode_place_object2(b"\x02\x01\x00")

    def test_reads_cws_compressed_input(self):
        result = parse_swf(fixture(b"CWS"))
        self.assertEqual(result["signature"], "CWS")
        self.assertEqual(result["sprites"][0]["character_id"], 491)

    def test_rejects_trailing_bytes_after_cws_zlib_stream(self):
        data = fixture(b"CWS") + b"\x00"
        with self.assertRaisesRegex(SwfFormatError, "bytes remain after CWS zlib stream"):
            parse_swf(data)

    def test_rejects_incomplete_cws_zlib_stream(self):
        data = fixture(b"CWS")[:-1]
        with self.assertRaisesRegex(SwfFormatError, "incomplete CWS zlib stream"):
            parse_swf(data)

    def test_rejects_truncated_tag_payload(self):
        with self.assertRaises(SwfFormatError):
            parse_swf(fixture(malformed=True))

    def test_rejects_top_level_tag_stream_without_end_tag(self):
        data = fixture()[:-2]  # remove the complete top-level End record
        data = data[:4] + struct.pack("<I", len(data)) + data[8:]
        with self.assertRaisesRegex(SwfFormatError, "SWF tag stream has no End tag"):
            parse_swf(data)

    def test_rejects_bytes_after_top_level_end_tag(self):
        data = fixture() + b"\x00\x00"
        data = data[:4] + struct.pack("<I", len(data)) + data[8:]
        with self.assertRaisesRegex(SwfFormatError, "bytes remain after top-level End tag"):
            parse_swf(data)

    def test_rejects_top_level_frame_count_mismatch(self):
        data = bytearray(fixture())
        # RECT is two bytes; FIXED8 frame rate follows it, then UI16 FrameCount.
        struct.pack_into("<H", data, 12, 2)
        with self.assertRaisesRegex(
            SwfFormatError, "declared SWF frame count 2 does not match 1 top-level ShowFrame tags"
        ):
            parse_swf(bytes(data))

    def test_rejects_define_sprite_frame_count_mismatch(self):
        data = bytearray(fixture())
        # FWS header (8) + RECT (2) + rate/count (4) + tag header (2);
        # DefineSprite's UI16 FrameCount follows its UI16 CharacterID.
        struct.pack_into("<H", data, 18, 3)
        with self.assertRaisesRegex(
            SwfFormatError,
            "DefineSprite CharacterID 491 declares 3 frames but contains 2 ShowFrame tags",
        ):
            parse_swf(bytes(data))

    def test_rejects_unsupported_lzma_signature(self):
        data = bytearray(fixture())
        data[:3] = b"ZWS"
        with self.assertRaisesRegex(SwfFormatError, "not supported"):
            parse_swf(bytes(data))

    def test_records_showframe_boundaries_without_collapsing_frames(self):
        sprite = parse_swf(fixture())["sprites"][0]
        shows = [item for item in sprite["tags"] if item["code"] == 1]
        self.assertEqual([item["frame_index"] for item in shows], [0, 1])

    def test_original_game_swf_contains_pinned_define_sprite_timelines(self):
        from pathlib import Path

        source = Path(__file__).resolve().parents[1] / "game.swf"
        result = parse_swf(source.read_bytes())
        by_id = {sprite["character_id"]: sprite for sprite in result["sprites"]}
        expected = {155: 37, 151: 38, 464: 38, 491: 74}
        for character_id, frame_count in expected.items():
            with self.subTest(character_id=character_id):
                self.assertIn(character_id, by_id)
                self.assertEqual(by_id[character_id]["declared_frame_count"], frame_count)
                self.assertEqual(by_id[character_id]["observed_showframe_count"], frame_count)

        hero = by_id[491]
        placements = [item for item in hero["tags"] if item["code"] == 26]
        self.assertEqual(len(placements), 12)
        decoded = [decode_place_object2(bytes.fromhex(item["payload_hex"])) for item in placements]
        self.assertTrue(all(item["depth"] > 0 for item in decoded))


    def test_decodes_matrix_translation_signed_twips(self):
        decoded = decode_matrix(bytes.fromhex("04e0"))
        self.assertEqual(decoded["scale_x_fixed"], 65536)
        self.assertEqual(decoded["scale_y_fixed"], 65536)
        self.assertEqual(decoded["translate_x_twips"], 1)
        self.assertEqual(decoded["translate_y_twips"], -1)
        self.assertEqual(decoded["bytes_consumed"], 2)

    def test_rejects_truncated_matrix_bits(self):
        with self.assertRaises(SwfFormatError):
            decode_matrix(b"")


    def test_decodes_remove_object2_depth(self):
        from scripts.swf_definesprite import decode_remove_object2
        self.assertEqual(decode_remove_object2(struct.pack("<H", 37)), {"depth": 37})

    def test_rejects_malformed_remove_object2_payload(self):
        from scripts.swf_definesprite import decode_remove_object2
        for payload in (b"", bytes.fromhex("01"), bytes.fromhex("010000")):
            with self.subTest(payload=payload):
                with self.assertRaises(SwfFormatError):
                    decode_remove_object2(payload)

    def test_rejects_zero_remove_object2_depth(self):
        from scripts.swf_definesprite import decode_remove_object2
        with self.assertRaisesRegex(SwfFormatError, "Depth must be non-zero"):
            decode_remove_object2(bytes.fromhex("0000"))

    def test_original_swf_remove_object2_records_have_valid_depth_payloads(self):
        from pathlib import Path
        from scripts.swf_definesprite import decode_remove_object2
        result = parse_swf((Path(__file__).resolve().parents[1] / "game.swf").read_bytes())
        removals = [tag for sprite in result["sprites"] for tag in sprite["tags"] if tag["code"] == 28]
        self.assertGreater(len(removals), 0)
        depths = [decode_remove_object2(bytes.fromhex(tag["payload_hex"]))["depth"] for tag in removals]
        self.assertTrue(all(depth > 0 for depth in depths))


    def test_integrates_matrix_in_place_object2_field_order(self):
        payload = (
            bytes.fromhex("06") + struct.pack("<HH", 4, 491)
            + bytes.fromhex("04e0") + b"tail"
        )
        decoded = decode_place_object2_matrix(payload)
        self.assertEqual(decoded["depth"], 4)
        self.assertEqual(decoded["character_id"], 491)
        self.assertEqual(decoded["matrix"]["translate_x_twips"], 1)
        self.assertEqual(decoded["matrix"]["translate_y_twips"], -1)
        self.assertEqual(decoded["remaining_payload_hex"], b"tail".hex())

    def test_original_hero_place_object2_matrix_records_decode(self):
        from pathlib import Path
        result = parse_swf((Path(__file__).resolve().parents[1] / "game.swf").read_bytes())
        hero = next(sprite for sprite in result["sprites"] if sprite["character_id"] == 491)
        placements = [item for item in hero["tags"] if item["code"] == 26]
        matrix_records = [
            decode_place_object2_matrix(bytes.fromhex(item["payload_hex"]))
            for item in placements
            if decode_place_object2(bytes.fromhex(item["payload_hex"]))["has_matrix"]
        ]
        self.assertGreater(len(matrix_records), 0)
        self.assertTrue(all(item["matrix"] is not None for item in matrix_records))


    def test_decodes_cxformwithalpha_identity_defaults(self):
        from scripts.swf_definesprite import decode_cxformwithalpha
        identity = decode_cxformwithalpha(bytes.fromhex("00"))
        self.assertEqual(identity["multipliers_fixed8"], [256, 256, 256, 256])
        self.assertEqual(identity["additive_terms"], [0, 0, 0, 0])
        self.assertEqual(identity["bytes_consumed"], 1)

    def test_integrates_cxformwithalpha_after_place_object2_matrix(self):
        payload = (
            bytes.fromhex("0e") + struct.pack("<HH", 4, 491)
            + bytes.fromhex("04e0") + bytes.fromhex("00") + b"tail"
        )
        decoded = decode_place_object2_matrix(payload)
        self.assertEqual(decoded["matrix"]["translate_x_twips"], 1)
        self.assertEqual(decoded["color_transform"]["multipliers_fixed8"], [256, 256, 256, 256])
        self.assertEqual(decoded["remaining_payload_hex"], b"tail".hex())

    def test_rejects_truncated_cxformwithalpha(self):
        from scripts.swf_definesprite import decode_cxformwithalpha
        with self.assertRaises(SwfFormatError):
            decode_cxformwithalpha(b"")


    def test_recursively_indexes_nested_define_sprites_with_parent_path(self):
        inner = struct.pack("<HH", 777, 1) + tag(1) + tag(0)
        outer_timeline = tag(39, inner) + tag(1) + tag(0)
        outer = struct.pack("<HH", 491, 1) + outer_timeline
        body = bytes.fromhex("0800") + struct.pack("<HH", 24 * 256, 1) + tag(39, outer) + tag(1) + tag(0)
        data = b"FWS" + bytes([10]) + struct.pack("<I", 8 + len(body)) + body

        sprites = parse_swf(data)["sprites"]
        by_id = {sprite["character_id"]: sprite for sprite in sprites}
        self.assertEqual(set(by_id), {491, 777})
        self.assertIsNone(by_id[491]["parent_character_id"])
        self.assertEqual(by_id[491]["path"], [491])
        self.assertEqual(by_id[777]["parent_character_id"], 491)
        self.assertEqual(by_id[777]["nesting_depth"], 1)
        self.assertEqual(by_id[777]["path"], [491, 777])
        self.assertEqual(by_id[777]["observed_showframe_count"], 1)


    def test_rejects_nonempty_top_level_end_tag_payload(self):
        data = fixture()[:-2] + tag(0, b"\\x00")
        data = data[:4] + struct.pack("<I", len(data)) + data[8:]
        with self.assertRaisesRegex(SwfFormatError, "End must have an empty payload"):
            parse_swf(data)


if __name__ == "__main__":
    unittest.main()

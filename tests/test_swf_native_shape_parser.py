import struct
import unittest
import zlib
from pathlib import Path

from scripts.swf_native_shape_parser import _matrix, _parse_shape_tag, parse_shape_definitions
from scripts.swf_shape_records import decode_shape_records


def pack_bits(fields):
    bits = "".join(format(value, f"0{width}b") for value, width in fields)
    bits += "0" * ((8 - len(bits) % 8) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


class NativeShapeParserTests(unittest.TestCase):
    def test_decodes_raw_matrix_scale_rotate_and_twips(self):
        # HasScale=1, N=2, scale=(1,-1); HasRotate=1, N=2,
        # rotate=(0,1); translate N=3, twips=(-2,3).
        encoded = pack_bits([
            (1, 1), (2, 5), (1, 2), (3, 2),
            (1, 1), (2, 5), (0, 2), (1, 2),
            (3, 5), (6, 3), (3, 3),
        ])
        matrix, end = _matrix(encoded, 0)
        self.assertEqual(matrix["scale_fixed16_raw"]["raw"], [1, -1])
        self.assertEqual(matrix["rotate_fixed16_raw"]["raw"], [0, 1])
        self.assertEqual(matrix["translate"]["raw_twips"], [-2, 3])
        self.assertEqual(end, len(encoded))

    def test_rejects_non_swf_and_truncated_matrix(self):
        with self.assertRaisesRegex(ValueError, "expected FWS or CWS"):
            parse_shape_definitions(b"not a swf")
        with self.assertRaisesRegex(ValueError, "truncated"):
            _matrix(b"\x80", 0)

    def test_requires_exact_top_level_end_tag(self):
        # RECT occupies 2 bytes; the frame header occupies 4.
        # The End tag is appended separately and is exactly the final 2 bytes.
        pre_end_body = bytes.fromhex("080000000000")
        valid = (
            b"FWS" + bytes([6])
            + struct.pack("<I", 8 + len(pre_end_body) + 2)
            + pre_end_body + b"\x00\x00"
        )
        self.assertEqual(parse_shape_definitions(valid), [])

        missing_end = (
            b"FWS" + bytes([6])
            + struct.pack("<I", 8 + len(pre_end_body))
            + pre_end_body
        )
        with self.assertRaisesRegex(ValueError, "missing top-level SWF End tag"):
            parse_shape_definitions(missing_end)

        trailing = valid + b"\x00"
        trailing = trailing[:4] + struct.pack("<I", len(trailing)) + trailing[8:]
        with self.assertRaisesRegex(ValueError, "unexpected bytes after SWF End tag"):
            parse_shape_definitions(trailing)

    def test_parses_nonempty_rgb_linestyle_before_shape_record_widths(self):
        # DefineShape (tag 2): CharacterID, zero RECT, empty FillStyleArray,
        # one RGB LineStyle, then FillBits=1/LineBits=0 and EndShapeRecord.
        rect = pack_bits([(1, 5), (0, 1), (0, 1), (0, 1), (0, 1)])
        body = (
            struct.pack("<H", 0x1234)
            + rect
            + bytes([0, 1])  # FillStyleArray count=0, LineStyleArray count=1
            + struct.pack("<H", 20)
            + bytes([0x12, 0x34, 0x56])
            + bytes([0x10])  # initial FillBits=1, LineBits=0
            + b"\\x00"  # EndShapeRecord
        )
        item = _parse_shape_tag(2, body, 100)
        self.assertEqual(item["line_styles_count"], 1)
        self.assertEqual(item["line_styles"], [{
            "index": 0,
            "width_twips": 20,
            "color_bytes": "123456",
        }])
        self.assertEqual(item["initial_fill_bits"], 1)
        self.assertEqual(item["initial_line_bits"], 0)
        self.assertEqual(item["shape_records_body_offset"], 12)

    def test_real_original_swf_contains_character_468_shape_definition(self):
        swf = Path(__file__).parents[1] / "game.swf"
        raw = swf.read_bytes()
        records = parse_shape_definitions(raw, character_id=468)
        self.assertTrue(records, "CharacterID 468 must resolve to a native DefineShape tag")
        self.assertTrue(all(item["fill_styles"] is not None for item in records))
        item = records[0]
        self.assertEqual(item["line_styles_count"], len(item["line_styles"]))
        # The real CharacterID 468 has one active fill-style index bit and no line-style index bits.
        self.assertEqual(item["initial_fill_bits"], 1)
        self.assertEqual(item["initial_line_bits"], 0)
        self.assertGreater(item["shape_records_decompressed_offset"], item["tag_body_file_offset"])
        self.assertGreater(item["shape_records_decompressed_end_offset"], item["shape_records_decompressed_offset"])
        body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
        start = item["shape_records_decompressed_offset"] - 8
        end = item["shape_records_decompressed_end_offset"] - 8
        shape_records_bytes = body[start:end]
        decoded = decode_shape_records(shape_records_bytes, item["initial_fill_bits"], item["initial_line_bits"])
        self.assertEqual(decoded["records"][-1]["type"], "end")
        self.assertGreater(len(decoded["records"]), 1)
        self.assertEqual(
            decoded["consumed_bytes"],
            len(shape_records_bytes),
            "ShapeRecords decoder must consume the complete DefineShape payload through its byte boundary",
        )
        # Cross-check against pinned FFDec CharacterID 468 SVG:
        # patternTransform=matrix(1.0667,0,0,1.0667,-17.05,-17.05).
        fill = records[0]["fill_styles"][0]
        self.assertEqual(fill["type"], 0x40)  # repeating bitmap
        self.assertEqual(fill["bitmap_character_id"], 415)
        matrix = fill["matrix"]
        self.assertEqual(matrix["scale_fixed16_raw"]["raw"], [1398100, 1398100])
        self.assertEqual(matrix["translate"]["raw_twips"], [-341, -341])
        self.assertEqual(matrix["byte_offset"], 233290)
        self.assertAlmostEqual(matrix["scale_fixed16_raw"]["raw"][0] / 65536 / 20, 1.0667, places=4)
        self.assertAlmostEqual(matrix["translate"]["raw_twips"][0] / 20, -17.05, places=2)


if __name__ == "__main__":
    unittest.main()

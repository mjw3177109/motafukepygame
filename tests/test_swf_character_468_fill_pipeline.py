"""End-to-end real-SWF check: CharacterID 468 -> TWIPS -> fill edges.

This is a source integration test, not a rasterization or pixel-parity claim.
"""
import hashlib
import unittest
import zlib
from pathlib import Path

from scripts.swf_native_shape_parser import parse_shape_definitions
from scripts.swf_shape_records import decode_shape_records
from scripts.swf_shape_geometry import build_shape_path
from scripts.swf_fill_edge_orientation import build_fill_edge_sets


EXPECTED_SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"


class Character468FillPipelineTests(unittest.TestCase):
    def test_real_character_468_reaches_oriented_fill_edge_sets(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        self.assertEqual(raw[:3], b"CWS")
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED_SWF_SHA256)

        definitions = parse_shape_definitions(raw, character_id=468)
        self.assertTrue(definitions, "real game.swf must contain CharacterID 468")
        shape = definitions[0]

        # Pin the real DefineShape FillStyle source values, not merely that a
        # non-empty edge set was produced. These are raw SWF values from the
        # independent native-parser regression and FFDec export audit.
        self.assertEqual(shape["tag_type"], 2)  # DefineShape
        self.assertGreater(len(shape["fill_styles"]), 0)
        bitmap_fill = shape["fill_styles"][0]
        self.assertEqual(bitmap_fill["type"], 0x40)  # repeating bitmap
        self.assertEqual(bitmap_fill["bitmap_character_id"], 415)
        matrix = bitmap_fill["matrix"]
        self.assertEqual(matrix["scale_fixed16_raw"]["raw"], [1398100, 1398100])
        self.assertEqual(matrix["translate"]["raw_twips"], [-341, -341])
        self.assertEqual(matrix["byte_offset"], 233290)

        body = zlib.decompress(raw[8:])
        start = shape["shape_records_decompressed_offset"] - 8
        end = shape["shape_records_decompressed_end_offset"] - 8
        source = body[start:end]
        decoded = decode_shape_records(
            source, shape["initial_fill_bits"], shape["initial_line_bits"]
        )
        self.assertEqual(decoded["records"][-1]["type"], "end")
        self.assertEqual(decoded["consumed_bytes"], len(source))

        # Pin the decoded source geometry against the independently published
        # CharacterID 468 census: 204 records, 199 edges (171 lines + 28 quads).
        self.assertEqual(len(decoded["records"]), 204)
        path = build_shape_path(decoded["records"])
        self.assertEqual(path["segment_count"], 199)
        self.assertEqual(
            sum(segment["type"] == "line" for segment in path["segments"]), 171
        )
        self.assertEqual(
            sum(segment["type"] == "quadratic" for segment in path["segments"]), 28
        )
        self.assertTrue(path["terminated"])

        # ShapeRecords style indices are one-based; zero means no fill.
        fill_count = len(shape["fill_styles"])
        for segment in path["segments"]:
            self.assertLessEqual(segment["fill_style_0"], fill_count)
            self.assertLessEqual(segment["fill_style_1"], fill_count)

        oriented = build_fill_edge_sets(path)
        self.assertEqual(oriented["fill_count"], 1)
        self.assertEqual(oriented["edge_count"], 199)
        self.assertFalse(oriented["closed_contours_inferred"])
        for edges in oriented["fills"].values():
            for edge in edges:
                self.assertEqual(type(edge["record_index"]), int)
                self.assertEqual(len(edge["start_twips"]), 2)
                self.assertEqual(len(edge["end_twips"]), 2)


if __name__ == "__main__":
    unittest.main()

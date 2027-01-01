import unittest
import zlib
from pathlib import Path

from scripts.swf_shape_contours import audit_fill_contours


class ShapeContourTopologyTests(unittest.TestCase):
    def test_closed_cycle_open_chain_and_branch_are_separated(self):
        report = audit_fill_contours({
            "edge_count": 9,
            "fills": {
                "1": [
                    {"record_index": 0, "start_twips": [0, 0], "end_twips": [10, 0]},
                    {"record_index": 1, "start_twips": [10, 0], "end_twips": [10, 10]},
                    {"record_index": 2, "start_twips": [10, 10], "end_twips": [0, 10]},
                    {"record_index": 3, "start_twips": [0, 10], "end_twips": [0, 0]},
                    {"record_index": 4, "start_twips": [20, 0], "end_twips": [30, 0]},
                    {"record_index": 5, "start_twips": [30, 0], "end_twips": [40, 0]},
                    {"record_index": 6, "start_twips": [50, 0], "end_twips": [60, 0]},
                    {"record_index": 7, "start_twips": [60, 0], "end_twips": [50, 10]},
                    {"record_index": 8, "start_twips": [60, 0], "end_twips": [60, 10]},
                ]
            },
        })
        self.assertEqual(report["edge_count"], 9)
        self.assertEqual(report["component_totals"], {
            "closed": 1, "open": 1, "branched": 1
        })
        self.assertFalse(report["closure_invented"])
        classes = [c["classification"] for c in report["fills"]["1"]["components"]]
        self.assertEqual(classes, ["closed", "open", "branched"])

    def test_empty_fill_set_is_valid(self):
        report = audit_fill_contours({"edge_count": 0, "fills": {}})
        self.assertEqual(report["fill_count"], 0)
        self.assertEqual(report["edge_count"], 0)

    def test_rejects_duplicate_record_identity(self):
        edge = {"record_index": 4, "start_twips": [0, 0], "end_twips": [1, 0]}
        with self.assertRaisesRegex(ValueError, "duplicate record_index"):
            audit_fill_contours({"fills": {"1": [edge, dict(edge)]}})

    def test_rejects_boolean_or_non_integer_declared_edge_count(self):
        edge = {"record_index": 0, "start_twips": [0, 0], "end_twips": [1, 0]}
        for invalid_count in (True, False, 1.0, -1):
            with self.subTest(edge_count=invalid_count):
                with self.assertRaisesRegex(ValueError, "non-negative integer"):
                    audit_fill_contours({
                        "edge_count": invalid_count,
                        "fills": {"1": [edge]},
                    })

    def test_rejects_non_integer_twips(self):
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            audit_fill_contours({
                "fills": {"1": [{"record_index": 0,
                                  "start_twips": [0, 0.5],
                                  "end_twips": [1, 0]}]}
            })


class RealCharacter468ContourAuditTests(unittest.TestCase):
    def test_real_swf_fill_edges_are_accounted_without_auto_closure(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        self.assertEqual(raw[:3], b"CWS")
        from scripts.swf_native_shape_parser import parse_shape_definitions
        from scripts.swf_shape_records import decode_shape_records
        from scripts.swf_shape_geometry import build_shape_path
        from scripts.swf_fill_edge_orientation import build_fill_edge_sets

        definitions = parse_shape_definitions(raw, character_id=468)
        self.assertTrue(definitions)
        shape = definitions[0]
        body = zlib.decompress(raw[8:])
        start = shape["shape_records_decompressed_offset"] - 8
        end = shape["shape_records_decompressed_end_offset"] - 8
        decoded = decode_shape_records(
            body[start:end], shape["initial_fill_bits"], shape["initial_line_bits"]
        )
        path = build_shape_path(decoded["records"])
        oriented = build_fill_edge_sets(path)
        report = audit_fill_contours(oriented)

        self.assertGreater(report["fill_count"], 0)
        self.assertEqual(report["edge_count"], oriented["edge_count"])
        self.assertEqual(
            sum(report["component_totals"].values()),
            sum(fill["component_count"] for fill in report["fills"].values()),
        )
        self.assertFalse(report["closure_invented"])
        self.assertEqual(report["coordinate_unit"], "TWIPS")


if __name__ == "__main__":
    unittest.main()

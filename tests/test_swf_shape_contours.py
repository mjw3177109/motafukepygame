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

from fractions import Fraction
from scripts.swf_shape_contour_area import audit_closed_contour_areas


class ExactContourAreaTests(unittest.TestCase):
    def test_square_area_is_exact(self):
        edges = [{"record_index": i, "type": "line", "start_twips": a, "end_twips": b}
                 for i, (a, b) in enumerate([
                     ([0, 0], [10, 0]), ([10, 0], [10, 10]),
                     ([10, 10], [0, 10]), ([0, 10], [0, 0])])]
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0, 1, 2, 3]}
        ]}}}
        result = audit_closed_contour_areas({"fills": {"1": edges}}, topology)
        self.assertEqual(
            result["fills"]["1"]["components"][0]["signed_area_twips2"],
            {"numerator": 100, "denominator": 1},
        )

    def test_quadratic_arch_area_is_analytic_and_fractional(self):
        edges = [
            {"record_index": 0, "type": "quadratic", "start_twips": [0, 0],
             "control_twips": [5, 10], "end_twips": [10, 0]},
            {"record_index": 1, "type": "line", "start_twips": [10, 0], "end_twips": [0, 0]},
        ]
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0, 1]}
        ]}}}
        result = audit_closed_contour_areas({"fills": {"1": edges}}, topology)
        self.assertEqual(
            result["fills"]["1"]["components"][0]["signed_area_twips2"],
            {"numerator": -100, "denominator": 3},
        )
        self.assertFalse(result["curve_flattening"])

    def test_open_component_area_is_not_fabricated(self):
        edges = [{"record_index": 0, "type": "line",
                  "start_twips": [0, 0], "end_twips": [10, 0]}]
        topology = {"fills": {"1": {"components": [
            {"classification": "open", "record_indices": [0]}
        ]}}}
        result = audit_closed_contour_areas({"fills": {"1": edges}}, topology)
        self.assertIsNone(result["fills"]["1"]["components"][0]["signed_area_twips2"])

    def test_real_character_468_closed_components_have_exact_areas(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        from scripts.swf_native_shape_parser import parse_shape_definitions
        from scripts.swf_shape_records import decode_shape_records
        from scripts.swf_shape_geometry import build_shape_path
        from scripts.swf_fill_edge_orientation import build_fill_edge_sets
        shape = parse_shape_definitions(raw, character_id=468)[0]
        body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
        start = shape["shape_records_decompressed_offset"] - 8
        end = shape["shape_records_decompressed_end_offset"] - 8
        decoded = decode_shape_records(body[start:end], shape["initial_fill_bits"],
                                       shape["initial_line_bits"])
        edges = build_fill_edge_sets(build_shape_path(decoded["records"]))
        topology = audit_fill_contours(edges)
        areas = audit_closed_contour_areas(edges, topology)
        components = [c for fill in areas["fills"].values() for c in fill["components"]]
        closed = [c for c in components if c["classification"] == "closed"]
        self.assertEqual(len(closed), 4)
        observed = sorted(
            Fraction(c["signed_area_twips2"]["numerator"],
                     c["signed_area_twips2"]["denominator"])
            for c in closed
        )
        self.assertEqual(observed, sorted([
            Fraction(814870, 3), Fraction(3, 1),
            Fraction(1, 2), Fraction(-14095, 6),
        ]))

    def test_area_audit_rejects_boolean_and_non_integer_coordinates(self):
        base_topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0]}
        ]}}}
        for point in ([True, 0], [0, 1.5], [0], "0,0"):
            with self.subTest(point=point):
                edge = {"record_index": 0, "start_twips": point,
                        "end_twips": [1, 0], "type": "line"}
                with self.assertRaisesRegex(ValueError, "integer TWIPS|two-coordinate"):
                    audit_closed_contour_areas({"fills": {"1": [edge]}}, base_topology)

    def test_area_audit_rejects_invalid_quadratic_control_point(self):
        edge = {"record_index": 0, "type": "quadratic", "start_twips": [0, 0],
                "control_twips": [False, 1], "end_twips": [1, 0]}
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)

    def test_area_audit_rejects_boolean_topology_record_identity(self):
        edge = {"record_index": 0, "type": "line", "start_twips": [0, 0],
                "end_twips": [1, 0]}
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [False]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "non-negative integers"):
            audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)

    def test_area_audit_rejects_unknown_edge_type_even_for_open_component(self):
        edge = {"record_index": 0, "type": "cubic", "start_twips": [0, 0],
                "end_twips": [1, 0]}
        topology = {"fills": {"1": {"components": [
            {"classification": "open", "record_indices": [0]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "unsupported contour edge type"):
            audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)


    def test_area_audit_rejects_unknown_topology_classification(self):
        edge = {"record_index": 0, "type": "line", "start_twips": [0, 0],
                "end_twips": [1, 0]}
        topology = {"fills": {"1": {"components": [
            {"classification": "closed-ish", "record_indices": [0]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "unsupported topology classification"):
            audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)

    def test_area_audit_rejects_non_string_topology_classification(self):
        edge = {"record_index": 0, "type": "line", "start_twips": [0, 0],
                "end_twips": [1, 0]}
        for classification in (None, [], {}, 1):
            with self.subTest(classification=classification):
                topology = {"fills": {"1": {"components": [
                    {"classification": classification, "record_indices": [0]}
                ]}}}
                with self.assertRaisesRegex(ValueError, "unsupported topology classification"):
                    audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)

    def test_area_audit_rejects_record_reused_across_components(self):
        edge = {"record_index": 0, "type": "line", "start_twips": [0, 0],
                "end_twips": [1, 0]}
        topology = {"fills": {"1": {"components": [
            {"classification": "open", "record_indices": [0]},
            {"classification": "branched", "record_indices": [0]},
        ]}}}
        with self.assertRaisesRegex(ValueError, "multiple topology components"):
            audit_closed_contour_areas({"fills": {"1": [edge]}}, topology)

    def test_area_audit_rejects_unaccounted_edge_record(self):
        edges = [
            {"record_index": 0, "type": "line", "start_twips": [0, 0],
             "end_twips": [1, 0]},
            {"record_index": 1, "type": "line", "start_twips": [1, 0],
             "end_twips": [2, 0]},
        ]
        topology = {"fills": {"1": {"components": [
            {"classification": "open", "record_indices": [0]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "does not account for every edge"):
            audit_closed_contour_areas({"fills": {"1": edges}}, topology)


    def test_area_audit_rejects_disconnected_cycles_claimed_as_one_component(self):
        edges = [
            {"record_index": 0, "type": "line", "start_twips": [0, 0], "end_twips": [1, 0]},
            {"record_index": 1, "type": "line", "start_twips": [1, 0], "end_twips": [0, 0]},
            {"record_index": 2, "type": "line", "start_twips": [10, 0], "end_twips": [11, 0]},
            {"record_index": 3, "type": "line", "start_twips": [11, 0], "end_twips": [10, 0]},
        ]
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0, 1, 2, 3]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "disconnected cycles"):
            audit_closed_contour_areas({"fills": {"1": edges}}, topology)

    def test_area_audit_rejects_open_chain_claimed_as_closed(self):
        edges = [
            {"record_index": 0, "type": "line", "start_twips": [0, 0], "end_twips": [1, 0]},
            {"record_index": 1, "type": "line", "start_twips": [1, 0], "end_twips": [2, 0]},
        ]
        topology = {"fills": {"1": {"components": [
            {"classification": "closed", "record_indices": [0, 1]}
        ]}}}
        with self.assertRaisesRegex(ValueError, "not a simple directed cycle"):
            audit_closed_contour_areas({"fills": {"1": edges}}, topology)

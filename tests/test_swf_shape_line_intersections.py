import unittest
from fractions import Fraction

from scripts.swf_shape_line_intersections import intersect_line_segments_twips


class ExactLineSegmentIntersectionTests(unittest.TestCase):
    def test_proper_crossing_has_exact_rational_point(self):
        result = intersect_line_segments_twips((0, 0), (3, 3), (0, 3), (3, 0))
        self.assertEqual(result, {
            "kind": "point", "contact": "proper",
            "point_twips": (Fraction(3, 2), Fraction(3, 2)),
        })

    def test_endpoint_touch_is_not_a_proper_crossing(self):
        result = intersect_line_segments_twips((0, 0), (2, 0), (2, 0), (2, 3))
        self.assertEqual(result, {
            "kind": "point", "contact": "endpoint",
            "point_twips": (Fraction(2), Fraction(0)),
        })

    def test_parallel_disjoint_segments_do_not_intersect(self):
        self.assertEqual(
            intersect_line_segments_twips((0, 0), (4, 0), (0, 1), (4, 1)),
            {"kind": "none"},
        )

    def test_collinear_positive_length_overlap_is_reported(self):
        result = intersect_line_segments_twips((0, 0), (5, 0), (3, 0), (1, 0))
        self.assertEqual(result, {
            "kind": "overlap",
            "overlap_twips": [
                (Fraction(1), Fraction(0)),
                (Fraction(3), Fraction(0)),
            ],
        })

    def test_collinear_single_point_contact(self):
        result = intersect_line_segments_twips((0, 0), (2, 0), (2, 0), (5, 0))
        self.assertEqual(result, {
            "kind": "point", "contact": "endpoint",
            "point_twips": (Fraction(2), Fraction(0)),
        })

    def test_vertical_crossing(self):
        result = intersect_line_segments_twips((2, -2), (2, 2), (0, 0), (4, 0))
        self.assertEqual(result["point_twips"], (Fraction(2), Fraction(0)))
        self.assertEqual(result["contact"], "proper")

    def test_rejects_zero_length_segments_and_non_integer_twips(self):
        with self.assertRaisesRegex(ValueError, "zero-length"):
            intersect_line_segments_twips((1, 1), (1, 1), (0, 0), (2, 2))
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            intersect_line_segments_twips((0.5, 0), (2, 2), (0, 2), (2, 0))


if __name__ == "__main__":
    unittest.main()

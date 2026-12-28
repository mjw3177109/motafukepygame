import unittest
from fractions import Fraction

from scripts.swf_line_quadratic_intersections import (
    intersect_line_quadratic_bezier_twips,
    quadratic_polynomial_strict_sign_on_unit_interval,
)


class ExactLineQuadraticIntersectionTests(unittest.TestCase):
    def test_two_proper_crossings_with_rational_parameters(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 3), (10, 3), (0, 0), (5, 8), (10, 0)
        )
        self.assertEqual(result["kind"], "points")
        self.assertEqual(
            [item["parameter_t"] for item in result["intersections"]],
            [Fraction(1, 4), Fraction(3, 4)],
        )
        self.assertEqual(
            [item["point_twips"] for item in result["intersections"]],
            [(Fraction(5, 2), Fraction(3)), (Fraction(15, 2), Fraction(3))],
        )
        self.assertEqual(
            [item["contact"] for item in result["intersections"]],
            ["proper", "proper"],
        )

    def test_double_root_is_tangent(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 4), (10, 4), (0, 0), (5, 8), (10, 0)
        )
        self.assertEqual(len(result["intersections"]), 1)
        self.assertEqual(result["intersections"][0]["parameter_t"], Fraction(1, 2))
        self.assertEqual(result["intersections"][0]["contact"], "tangent")

    def test_no_real_intersection(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 5), (10, 5), (0, 0), (5, 8), (10, 0)
        )
        self.assertEqual(result, {"kind": "none", "intersections": []})

    def test_curve_endpoints_are_endpoint_contacts(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 0), (10, 0), (0, 0), (5, 5), (10, 0)
        )
        self.assertEqual(
            [item["contact"] for item in result["intersections"]],
            ["endpoint", "endpoint"],
        )

    def test_intersections_outside_finite_line_segment_are_discarded(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 3), (1, 3), (0, 0), (5, 8), (10, 0)
        )
        self.assertEqual(result, {"kind": "none", "intersections": []})

    def test_linear_cross_product_degeneracy_is_supported(self):
        result = intersect_line_quadratic_bezier_twips(
            (0, 0), (10, 0), (0, -1), (5, 0), (10, 1)
        )
        self.assertEqual(len(result["intersections"]), 1)
        self.assertEqual(result["intersections"][0]["parameter_t"], Fraction(1, 2))
        self.assertEqual(result["intersections"][0]["contact"], "proper")

    def test_strict_bernstein_sign_certifies_no_root_on_unit_interval(self):
        self.assertEqual(
            quadratic_polynomial_strict_sign_on_unit_interval(4, 70, -80),
            -1,
        )
        result = intersect_line_quadratic_bezier_twips(
            (110, -96), (105, -97),
            (115, -111), (110, -105), (111, -97),
        )
        self.assertEqual(result, {"kind": "none", "intersections": []})

    def test_bernstein_sign_certificate_requires_strict_common_sign(self):
        self.assertEqual(quadratic_polynomial_strict_sign_on_unit_interval(1, -1, 0), 0)
        self.assertEqual(quadratic_polynomial_strict_sign_on_unit_interval(1, 0, 1), 1)
        self.assertEqual(quadratic_polynomial_strict_sign_on_unit_interval(-1, 0, -1), -1)

    def test_irrational_root_fails_closed(self):
        with self.assertRaisesRegex(NotImplementedError, "irrational"):
            intersect_line_quadratic_bezier_twips(
                (0, 2), (10, 2), (0, 0), (5, 8), (10, 0)
            )

    def test_collinear_overlap_fails_closed(self):
        with self.assertRaisesRegex(NotImplementedError, "collinear"):
            intersect_line_quadratic_bezier_twips(
                (0, 0), (10, 0), (0, 0), (5, 0), (10, 0)
            )

    def test_rejects_zero_length_line(self):
        with self.assertRaisesRegex(ValueError, "zero-length"):
            intersect_line_quadratic_bezier_twips(
                (0, 0), (0, 0), (0, -1), (5, 0), (10, 1)
            )

    def test_rejects_non_integer_twips(self):
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            intersect_line_quadratic_bezier_twips(
                (0, 0), (10, 0), (0, -1), (5, 0.5), (10, 1)
            )

    def test_reversing_line_preserves_points_and_reverses_line_parameter(self):
        forward = intersect_line_quadratic_bezier_twips(
            (0, 3), (10, 3), (0, 0), (5, 8), (10, 0)
        )["intersections"]
        reverse = intersect_line_quadratic_bezier_twips(
            (10, 3), (0, 3), (0, 0), (5, 8), (10, 0)
        )["intersections"]
        self.assertEqual(
            [(item["parameter_t"], item["point_twips"], item["contact"]) for item in forward],
            [(item["parameter_t"], item["point_twips"], item["contact"]) for item in reverse],
        )
        for left, right in zip(forward, reverse):
            self.assertEqual(right["parameter_u"], 1 - left["parameter_u"])

    def test_reversing_curve_preserves_geometric_intersection_set(self):
        forward = intersect_line_quadratic_bezier_twips(
            (0, 3), (10, 3), (0, 0), (5, 8), (10, 0)
        )["intersections"]
        reverse = intersect_line_quadratic_bezier_twips(
            (0, 3), (10, 3), (10, 0), (5, 8), (0, 0)
        )["intersections"]
        forward_by_point = {
            item["point_twips"]: item for item in forward
        }
        reverse_by_point = {
            item["point_twips"]: item for item in reverse
        }
        self.assertEqual(set(forward_by_point), set(reverse_by_point))
        for point, item in forward_by_point.items():
            reversed_item = reverse_by_point[point]
            self.assertEqual(reversed_item["contact"], item["contact"])
            self.assertEqual(reversed_item["parameter_t"], 1 - item["parameter_t"])
            self.assertEqual(reversed_item["parameter_u"], item["parameter_u"])


if __name__ == "__main__":
    unittest.main()

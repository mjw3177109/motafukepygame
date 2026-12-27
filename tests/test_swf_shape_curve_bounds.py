import unittest
from fractions import Fraction

from scripts.swf_shape_curve_bounds import edge_bounds_twips


class ExactCurveBoundsTests(unittest.TestCase):
    def test_line_bounds_use_endpoints(self):
        self.assertEqual(edge_bounds_twips({
            "type": "line", "start_twips": [8, -2], "end_twips": [-4, 6],
        }), {
            "min_x": Fraction(-4), "max_x": Fraction(8),
            "min_y": Fraction(-2), "max_y": Fraction(6),
        })

    def test_quadratic_interior_extremum_is_included_exactly(self):
        # x(t) = 20t(1-t), with exact maximum 5 at t=1/2.
        result = edge_bounds_twips({
            "type": "quadratic", "start_twips": [0, 0],
            "control_twips": [10, 12], "end_twips": [0, 0],
        })
        self.assertEqual(result, {
            "min_x": Fraction(0), "max_x": Fraction(5),
            "min_y": Fraction(0), "max_y": Fraction(6),
        })

    def test_extremum_outside_unit_interval_is_ignored(self):
        result = edge_bounds_twips({
            "type": "quadratic", "start_twips": [0, 0],
            "control_twips": [-10, 2], "end_twips": [10, 0],
        })
        self.assertEqual(result["min_x"], Fraction(-10, 3))
        self.assertEqual(result["max_x"], Fraction(10))

    def test_rejects_float_twips(self):
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            edge_bounds_twips({
                "type": "line", "start_twips": [0, 0.5], "end_twips": [1, 1],
            })

    def test_rejects_unknown_edge_type(self):
        with self.assertRaisesRegex(ValueError, "unsupported edge type"):
            edge_bounds_twips({
                "type": "cubic", "start_twips": [0, 0], "end_twips": [1, 1],
            })


if __name__ == "__main__":
    unittest.main()

"""Regression and real-source integration checks for CharacterID 468 line/quadratic audit."""
import unittest
from pathlib import Path

from scripts.swf_character_468_line_quadratic_audit import (
    build_character_468_line_quadratic_audit,
)
from scripts.swf_line_quadratic_intersections import (
    line_quadratic_bounds_disjoint,
    line_quadratic_implicit_polynomial_twips,
)


class Character468LineQuadraticAuditTests(unittest.TestCase):
    def test_real_character_468_pair_census_is_exhaustive(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        report = build_character_468_line_quadratic_audit(raw)
        self.assertEqual(report["source"]["character_id"], 468)
        self.assertEqual(report["geometry"]["shape_record_count"], 204)
        self.assertEqual(report["geometry"]["segment_count"], 199)
        self.assertEqual(report["geometry"]["line_count"], 171)
        self.assertEqual(report["geometry"]["quadratic_count"], 28)
        audit = report["pair_audit"]
        self.assertEqual(audit["candidate_pairs"], 171 * 28)
        self.assertEqual(
            audit["broadphase_proven_disjoint_pairs"]
            + audit["supported_pairs"]
            + audit["unsupported_pairs"],
            audit["candidate_pairs"],
        )
        self.assertTrue(audit["accounting_complete"])
        self.assertTrue(audit["unsupported_means_unresolved_not_no_intersection"])
        self.assertTrue(audit["broadphase_disjoint_is_proven_no_intersection"])
        self.assertEqual(
            sum(audit["unsupported_reasons"].values()),
            audit["unsupported_pairs"],
        )

    def test_only_unresolved_real_pair_exports_reproducible_integer_equation(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        report = build_character_468_line_quadratic_audit(raw)
        unresolved = report["pair_audit"]["unresolved_examples_first_100"]
        self.assertEqual(len(unresolved), 1)
        pair = unresolved[0]
        self.assertEqual(pair["line_record_index"], 150)
        self.assertEqual(pair["quadratic_record_index"], 148)
        self.assertEqual(pair["reason"], "irrational quadratic intersection parameters are unsupported")
        for key in (
            "line_start_twips", "line_end_twips", "curve_start_twips",
            "curve_control_twips", "curve_end_twips",
        ):
            self.assertEqual(len(pair[key]), 2)
            self.assertTrue(all(type(value) is int for value in pair[key]))
        coefficients = pair["implicit_polynomial_abc"]
        self.assertEqual(len(coefficients), 3)
        self.assertTrue(all(type(value) is int for value in coefficients))
        self.assertNotEqual(coefficients, [0, 0, 0])

    def test_implicit_polynomial_coefficients_are_exact_integers(self):
        self.assertEqual(
            line_quadratic_implicit_polynomial_twips(
                (0, 0), (10, 0), (0, 1), (1, -1), (2, 1)
            ),
            (-40, 40, -10),
        )


class ConservativeBoundsTests(unittest.TestCase):
    def test_separated_boxes_are_proven_disjoint(self):
        self.assertTrue(line_quadratic_bounds_disjoint(
            (0, 0), (4, 0), (10, 10), (12, 15), (14, 10)
        ))

    def test_touching_boxes_are_not_discarded(self):
        self.assertFalse(line_quadratic_bounds_disjoint(
            (0, 10), (10, 10), (10, 10), (12, 15), (14, 10)
        ))

    def test_overlapping_boxes_are_retained_for_exact_test(self):
        self.assertFalse(line_quadratic_bounds_disjoint(
            (0, 0), (10, 0), (4, -2), (5, 3), (6, -2)
        ))

    def test_rejects_non_integer_twips(self):
        with self.assertRaisesRegex(ValueError, "integer TWIPS"):
            line_quadratic_bounds_disjoint(
                (0, 0), (10, 0), (4, -2), (5, 3.5), (6, -2)
            )


if __name__ == "__main__":
    unittest.main()

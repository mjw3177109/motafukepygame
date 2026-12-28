"""Regression and real-source integration checks for CharacterID 468 line/quadratic audit."""
import unittest
from pathlib import Path

from scripts.swf_character_468_line_quadratic_audit import (
    build_character_468_line_quadratic_audit,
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
            audit["supported_pairs"] + audit["unsupported_pairs"],
            audit["candidate_pairs"],
        )
        self.assertTrue(audit["accounting_complete"])
        self.assertTrue(audit["unsupported_means_unresolved_not_no_intersection"])
        self.assertEqual(
            sum(audit["unsupported_reasons"].values()),
            audit["unsupported_pairs"],
        )


if __name__ == "__main__":
    unittest.main()

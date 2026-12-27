"""Real-source regression for CharacterID 468 line/line intersections."""
import json
import unittest
from pathlib import Path

from scripts.swf_shape_real_line_audit import build_real_line_intersection_report


class RealCharacter468LineIntersectionTests(unittest.TestCase):
    def test_original_swf_line_edges_are_audited_without_flattening_curves(self):
        raw = (Path(__file__).parents[1] / "game.swf").read_bytes()
        report = build_real_line_intersection_report(raw, character_id=468)

        self.assertEqual(
            report["source"]["swf_sha256"],
            "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
        )
        self.assertEqual(report["source"]["character_id"], 468)
        self.assertGreater(report["decoded"]["fill_edge_count"], 0)
        totals = report["totals"]
        print("REAL_CHARACTER_468_LINE_INTERSECTION_SUMMARY=" + json.dumps({
            "source": report["source"],
            "decoded": report["decoded"],
            "totals": totals,
            "fills": {key: {name: value for name, value in fill.items() if name != "samples"}
                      for key, fill in report["fills"].items()},
        }, sort_keys=True))
        # Pinned source-derived baseline from the audited game.swf SHA above.
        # This is a parser/geometry regression guard, not a claim that endpoint
        # contacts are self-intersections or that excluded curves were checked.
        self.assertEqual(report["decoded"]["record_count"], 204)
        self.assertEqual(report["decoded"]["segment_count"], 199)
        self.assertEqual(report["decoded"]["fill_edge_count"], 199)
        self.assertEqual(totals, {
            "line_edges": 171,
            "quadratic_edges_excluded": 28,
            "tested_line_pairs": 14535,
            "proper_crossings": 0,
            "endpoint_contacts": 147,
            "collinear_overlaps": 0,
            "disjoint_pairs": 14388,
        })
        self.assertGreater(totals["line_edges"], 1)
        self.assertGreater(totals["tested_line_pairs"], 0)
        self.assertEqual(
            totals["tested_line_pairs"],
            totals["proper_crossings"] + totals["endpoint_contacts"]
            + totals["collinear_overlaps"] + totals["disjoint_pairs"],
        )
        self.assertGreaterEqual(totals["quadratic_edges_excluded"], 0)
        self.assertEqual(
            totals["tested_line_pairs"],
            sum(
                fill["tested_line_pairs"]
                for fill in report["fills"].values()
            ),
        )


if __name__ == "__main__":
    unittest.main()

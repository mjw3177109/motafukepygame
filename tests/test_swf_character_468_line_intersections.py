"""Real-source regression for CharacterID 468 line/line intersections."""
import json
import unittest
from pathlib import Path

from scripts.swf_shape_real_line_audit import build_real_line_intersection_report
from scripts.swf_shape_endpoint_contacts import classify_endpoint_contact, summarize_endpoint_contacts


class EndpointContactRelationTests(unittest.TestCase):
    def edge(self, record, start, end):
        return {"record_index": record, "start_twips": list(start), "end_twips": list(end)}

    def test_directed_join(self):
        self.assertEqual(
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (10, 0), (10, 10)), (10, 0)),
            "directed_join",
        )

    def test_same_start_and_same_end_are_not_directed_joins(self):
        self.assertEqual(
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (0, 0), (0, 10)), (0, 0)),
            "same_start",
        )
        self.assertEqual(
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (0, 10), (10, 0)), (10, 0)),
            "same_end",
        )

    def test_endpoint_on_other_edge_interior(self):
        self.assertEqual(
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (5, 0), (5, 10)), (5, 0)),
            "endpoint_on_interior",
        )

    def test_rejects_point_that_is_not_an_endpoint(self):
        with self.assertRaisesRegex(ValueError, "lie on both"):
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (10, 0), (10, 10)), (5, 5))

    def test_rejects_endpoint_of_one_edge_outside_the_other_segment(self):
        with self.assertRaisesRegex(ValueError, "lie on both"):
            classify_endpoint_contact(self.edge(1, (0, 0), (10, 0)),
                                      self.edge(2, (20, 0), (20, 10)), (0, 0))

    def test_rejects_zero_length_contact_edge(self):
        with self.assertRaisesRegex(ValueError, "zero-length"):
            classify_endpoint_contact(self.edge(1, (0, 0), (0, 0)),
                                      self.edge(2, (0, 0), (10, 0)), (0, 0))

    def test_summary_preserves_all_relation_buckets(self):
        a = self.edge(1, (0, 0), (10, 0))
        b = self.edge(2, (10, 0), (10, 10))
        report = summarize_endpoint_contacts([{
            "first": a, "second": b, "point_twips": (10, 0)
        }])
        self.assertEqual(report["contact_count"], 1)
        self.assertEqual(report["relation_counts"]["directed_join"], 1)
        self.assertFalse(report["self_intersection_inferred"])

    def test_relation_is_invariant_when_edge_pair_order_is_swapped(self):
        cases = (
            (self.edge(1, (0, 0), (10, 0)),
             self.edge(2, (10, 0), (10, 10)), (10, 0), "directed_join"),
            (self.edge(1, (0, 0), (10, 0)),
             self.edge(2, (0, 0), (0, 10)), (0, 0), "same_start"),
            (self.edge(1, (0, 0), (10, 0)),
             self.edge(2, (0, 10), (10, 0)), (10, 0), "same_end"),
            (self.edge(1, (0, 0), (10, 0)),
             self.edge(2, (5, 0), (5, 10)), (5, 0), "endpoint_on_interior"),
        )
        for first, second, point, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(
                    classify_endpoint_contact(first, second, point), expected
                )
                self.assertEqual(
                    classify_endpoint_contact(second, first, point), expected
                )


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
        self.assertEqual(report["decoded"]["record_count"], 204)
        self.assertEqual(report["decoded"]["segment_count"], 199)
        self.assertEqual(report["decoded"]["fill_edge_count"], 199)
        self.assertEqual(totals["line_edges"], 171)
        self.assertEqual(totals["quadratic_edges_excluded"], 28)
        self.assertEqual(totals["tested_line_pairs"], 14535)
        self.assertEqual(totals["proper_crossings"], 0)
        self.assertEqual(totals["endpoint_contacts"], 147)
        self.assertEqual(totals["collinear_overlaps"], 0)
        self.assertEqual(totals["disjoint_pairs"], 14388)
        relations = totals["endpoint_contact_relations"]
        self.assertEqual(relations, {
            "directed_join": 147,
            "same_start": 0,
            "same_end": 0,
            "endpoint_on_interior": 0,
        })
        self.assertEqual(sum(relations.values()), totals["endpoint_contacts"])
        self.assertGreater(totals["line_edges"], 1)
        self.assertGreater(totals["tested_line_pairs"], 0)
        self.assertEqual(
            totals["tested_line_pairs"],
            totals["proper_crossings"] + totals["endpoint_contacts"]
            + totals["collinear_overlaps"] + totals["disjoint_pairs"],
        )
        self.assertEqual(
            totals["tested_line_pairs"],
            sum(fill["tested_line_pairs"] for fill in report["fills"].values()),
        )


if __name__ == "__main__":
    unittest.main()

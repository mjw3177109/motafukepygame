import unittest

from scripts.swf_fill_edge_orientation import build_fill_edge_sets


class FillEdgeOrientationTests(unittest.TestCase):
    def test_fill_style_1_keeps_edge_direction(self):
        result = build_fill_edge_sets({"segments": [{
            "type": "line", "record_index": 4,
            "start_twips": [1, 2], "end_twips": [8, 9],
            "fill_style_0": 0, "fill_style_1": 3,
        }]})
        edge = result["fills"]["3"][0]
        self.assertEqual(edge["start_twips"], [1, 2])
        self.assertEqual(edge["end_twips"], [8, 9])
        self.assertFalse(edge["reversed"])
        self.assertEqual(edge["source_side"], "fill_style_1")

    def test_fill_style_0_reverses_edge_direction(self):
        result = build_fill_edge_sets({"segments": [{
            "type": "quadratic", "record_index": 7,
            "start_twips": [0, 0], "control_twips": [5, 8],
            "end_twips": [10, 0], "fill_style_0": 2, "fill_style_1": 0,
        }]})
        edge = result["fills"]["2"][0]
        self.assertEqual(edge["start_twips"], [10, 0])
        self.assertEqual(edge["control_twips"], [5, 8])
        self.assertEqual(edge["end_twips"], [0, 0])
        self.assertTrue(edge["reversed"])

    def test_same_nonzero_fill_on_both_sides_is_internal(self):
        result = build_fill_edge_sets({"segments": [{
            "type": "line", "start_twips": [0, 0], "end_twips": [1, 1],
            "fill_style_0": 2, "fill_style_1": 2,
        }]})
        self.assertEqual(result["fills"], {})
        self.assertEqual(result["edge_count"], 0)

    def test_does_not_invent_contour_closure(self):
        result = build_fill_edge_sets({"segments": [{
            "type": "line", "start_twips": [0, 0], "end_twips": [1, 0],
            "fill_style_0": 0, "fill_style_1": 1,
        }]})
        self.assertFalse(result["closed_contours_inferred"])

    def test_rejects_non_integer_twips_and_style_indices(self):
        for bad_segment in (
            {"type": "line", "start_twips": [0.5, 0], "end_twips": [1, 1]},
            {"type": "line", "start_twips": [0, 0], "end_twips": [1, 1],
             "fill_style_0": -1},
        ):
            with self.subTest(segment=bad_segment):
                with self.assertRaises(ValueError):
                    build_fill_edge_sets({"segments": [bad_segment]})


if __name__ == "__main__":
    unittest.main()

import unittest

from scripts.swf_shape_geometry import build_shape_path


class ShapeGeometryTests(unittest.TestCase):
    def test_accumulates_move_straight_and_quadratic_edges_in_twips(self):
        records = [
            {"type": "style_change", "move_to_twips": [100, 200],
             "fill_style_0": 2, "fill_style_1": 3, "line_style": 1},
            {"type": "straight_edge", "delta": [30, -10]},
            {"type": "curved_edge", "control_delta": [5, 15],
             "anchor_delta": [20, -5]},
            {"type": "end"},
        ]
        result = build_shape_path(records)
        self.assertEqual(result["segment_count"], 2)
        self.assertEqual(result["segments"][0], {
            "type": "line", "record_index": 1,
            "start_twips": [100, 200], "end_twips": [130, 190],
            "fill_style_0": 2, "fill_style_1": 3, "line_style": 1,
        })
        self.assertEqual(result["segments"][1], {
            "type": "quadratic", "record_index": 2,
            "start_twips": [130, 190], "control_twips": [135, 205],
            "end_twips": [155, 200],
            "fill_style_0": 2, "fill_style_1": 3, "line_style": 1,
        })
        self.assertEqual(result["final_position_twips"], [155, 200])
        self.assertTrue(result["terminated"])

    def test_move_to_is_absolute_and_style_changes_apply_to_following_edges(self):
        result = build_shape_path([
            {"type": "straight_edge", "delta": [4, 6]},
            {"type": "style_change", "move_to_twips": [-20, 40],
             "fill_style_1": 7},
            {"type": "straight_edge", "delta": [2, -3]},
            {"type": "end"},
        ])
        self.assertEqual(result["segments"][0]["end_twips"], [4, 6])
        self.assertEqual(result["segments"][1]["start_twips"], [-20, 40])
        self.assertEqual(result["segments"][1]["end_twips"], [-18, 37])
        self.assertEqual(result["segments"][1]["fill_style_1"], 7)

    def test_rejects_boolean_float_and_string_coordinates(self):
        for bad in (True, 1.5, "12"):
            with self.subTest(value=bad):
                with self.assertRaisesRegex(ValueError, "integer"):
                    build_shape_path([
                        {"type": "straight_edge", "delta": [bad, 0]},
                        {"type": "end"},
                    ])

    def test_rejects_negative_or_boolean_style_indices(self):
        for bad in (-1, True, 2.0):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    build_shape_path([
                        {"type": "style_change", "fill_style_0": bad},
                        {"type": "end"},
                    ])

    def test_requires_end_record(self):
        with self.assertRaisesRegex(ValueError, "missing EndShapeRecord"):
            build_shape_path([{"type": "straight_edge", "delta": [1, 1]}])

    def test_rejects_unknown_record(self):
        with self.assertRaisesRegex(ValueError, "unsupported ShapeRecords"):
            build_shape_path([{"type": "new_styles"}, {"type": "end"}])


if __name__ == "__main__":
    unittest.main()

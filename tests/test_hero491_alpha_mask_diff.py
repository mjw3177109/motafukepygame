import io
import unittest

from PIL import Image

from scripts.hero491_alpha_mask_diff import alpha_mask_diff, run_alpha_mask_diff


def rgba_png(pixels, width, height):
    image = Image.new("RGBA", (width, height))
    image.putdata(pixels)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


class Hero491AlphaMaskDiffTests(unittest.TestCase):
    def test_reports_exact_pixel_coordinates_and_alpha_values(self):
        reference = rgba_png([(0, 0, 0, 0), (0, 0, 0, 255), (0, 0, 0, 128), (0, 0, 0, 255)], 2, 2)
        actual = rgba_png([(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 128), (0, 0, 0, 200)], 2, 2)
        report = alpha_mask_diff(reference, actual)
        self.assertEqual(report["different_alpha_pixels"], 2)
        self.assertEqual(report["alpha_transition_counts"], {
            "spurious_coverage": 0,
            "missing_coverage": 1,
            "coverage_magnitude": 1,
        })
        self.assertEqual(report["alpha_difference_bounds"], {"min_x": 1, "min_y": 0, "max_x": 1, "max_y": 1})
        self.assertEqual(report["coordinates"], [
            {"x": 1, "y": 0, "reference_alpha": 255, "actual_alpha": 0, "absolute_delta": 255},
            {"x": 1, "y": 1, "reference_alpha": 255, "actual_alpha": 200, "absolute_delta": 55},
        ])

    def test_rejects_dimension_mismatch(self):
        reference = rgba_png([(0, 0, 0, 255)], 1, 1)
        actual = rgba_png([(0, 0, 0, 255), (0, 0, 0, 255)], 2, 1)
        with self.assertRaisesRegex(ValueError, "dimensions differ"):
            alpha_mask_diff(reference, actual)

    def test_pinned_hero491_alpha_difference_count_and_coordinate_map(self):
        report = run_alpha_mask_diff()
        self.assertEqual(report["different_alpha_pixels"], 165)
        self.assertEqual(len(report["coordinates"]), 165)
        self.assertEqual(report["alpha_transition_counts"], {
            "spurious_coverage": 64,
            "missing_coverage": 0,
            "coverage_magnitude": 101,
        })
        self.assertIsNotNone(report["alpha_difference_bounds"])
        self.assertTrue(all(0 <= item["x"] < 32 and 0 <= item["y"] < 32 for item in report["coordinates"]))


if __name__ == "__main__":
    unittest.main()

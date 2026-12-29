import unittest

from scripts.hero491_fixed16_matrix_experiment import run_experiment


class Hero491Fixed16MatrixExperimentTests(unittest.TestCase):
    def test_baseline_is_reproduced_and_fixed16_variant_is_measured(self):
        result = run_experiment()

        baseline = result["baseline_vs_ffdec"]
        fixed16 = result["fixed16_vs_ffdec"]
        between = result["baseline_vs_fixed16"]

        # The baseline must reproduce the pinned historical failure exactly.
        self.assertEqual(baseline["different_pixels"], 630)
        self.assertFalse(baseline["exact_equal"])
        self.assertEqual(baseline["pixel_classes"]["opaque_to_opaque_rgb"], 465)
        self.assertEqual(baseline["pixel_classes"]["opaque_to_partial"], 97)
        self.assertEqual(baseline["pixel_classes"]["transparent_to_partial"], 64)

        # Pin the measured FIXED16 outcome, not merely its image dimensions.
        # These assertions prevent a future renderer/library change from
        # silently invalidating the reported 630 -> 614 improvement.
        self.assertEqual(fixed16["different_pixels"], 614)
        self.assertFalse(fixed16["exact_equal"])
        self.assertEqual(fixed16["pixel_classes"]["equal"], 410)
        self.assertEqual(fixed16["pixel_classes"]["opaque_to_opaque_rgb"], 449)
        self.assertEqual(fixed16["pixel_classes"]["opaque_to_partial"], 97)
        self.assertEqual(fixed16["pixel_classes"]["transparent_to_partial"], 64)

        # The A/B pair itself is also pinned: 399 RGBA pixels differ.
        self.assertEqual(between["different_pixels"], 399)
        self.assertEqual(between["pixel_classes"]["equal"], 625)
        self.assertFalse(between["exact_equal"])

        self.assertEqual(fixed16["total_pixels"], 1024)
        self.assertEqual(between["total_pixels"], 1024)
        self.assertEqual(len(result["render_sha256"]["fixed16_svg"]), 64)


if __name__ == "__main__":
    unittest.main()

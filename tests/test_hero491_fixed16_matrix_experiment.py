import unittest

from scripts.hero491_fixed16_matrix_experiment import run_experiment


class Hero491Fixed16MatrixExperimentTests(unittest.TestCase):
    def test_baseline_is_reproduced_and_fixed16_variant_is_measured(self):
        result = run_experiment()
        self.assertEqual(result["baseline_vs_ffdec"]["different_pixels"], 630)
        self.assertFalse(result["baseline_vs_ffdec"]["exact_equal"])
        self.assertEqual(result["baseline_vs_ffdec"]["pixel_classes"]["opaque_to_opaque_rgb"], 465)
        self.assertEqual(result["baseline_vs_ffdec"]["pixel_classes"]["opaque_to_partial"], 97)
        self.assertEqual(result["baseline_vs_ffdec"]["pixel_classes"]["transparent_to_partial"], 64)
        self.assertEqual(result["fixed16_vs_ffdec"]["total_pixels"], 1024)
        self.assertEqual(result["baseline_vs_fixed16"]["total_pixels"], 1024)
        self.assertEqual(len(result["render_sha256"]["fixed16_svg"]), 64)


if __name__ == "__main__":
    unittest.main()

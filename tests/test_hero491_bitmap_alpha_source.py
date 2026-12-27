import unittest

from scripts.hero491_bitmap_alpha_source import inspect_bitmap_alpha


class Hero491BitmapAlphaSourceTests(unittest.TestCase):
    def test_embedded_bitmap_and_final_frame_alpha_are_reported_separately(self):
        report = inspect_bitmap_alpha()
        bitmap = report["embedded_bitmap_alpha"]
        frame = report["final_ffdec_frame_alpha"]

        self.assertEqual(report["experiment"], "hero491-intrinsic-bitmap-alpha")
        self.assertEqual(bitmap["pixels"], 1024)
        self.assertEqual(frame["pixels"], 1024)
        self.assertEqual(bitmap["transparent"] + bitmap["partial"] + bitmap["opaque"], 1024)
        self.assertEqual(frame["transparent"] + frame["partial"] + frame["opaque"], 1024)
        self.assertEqual(sum(bitmap["alpha_histogram"].values()), 1024)
        self.assertEqual(sum(frame["alpha_histogram"].values()), 1024)
        self.assertEqual(len(report["bitmap_png_sha256"]), 64)
        self.assertEqual(len(report["ffdec_frame_png_sha256"]), 64)
        self.assertIn("not a pixel-aligned comparison", report["interpretation"])


if __name__ == "__main__":
    unittest.main()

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

        # Pin the source fact established by the FFDec-exported CharacterID 468 fixture:
        # its embedded 32x32 PNG is fully opaque; final-frame transparency is introduced
        # later by shape coverage/clipping/compositing, not intrinsic Bitmap alpha.
        self.assertEqual(
            report["bitmap_png_sha256"],
            "5814f0bb6abd0e2f5a202ded5f3263cd98d8dba53f516bf73fb49034771387e9",
        )
        self.assertEqual(bitmap["alpha_histogram"], {"255": 1024})
        self.assertEqual(bitmap["transparent"], 0)
        self.assertEqual(bitmap["partial"], 0)
        self.assertEqual(bitmap["opaque"], 1024)

        self.assertEqual(frame["alpha_histogram"], {"0": 334, "246": 4, "255": 686})


if __name__ == "__main__":
    unittest.main()

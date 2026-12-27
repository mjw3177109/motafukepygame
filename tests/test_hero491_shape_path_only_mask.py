import unittest

from scripts.hero491_shape_path_only_mask import build_path_only_svg, build_report


class Hero491PathOnlyMaskTests(unittest.TestCase):
    def test_removes_pattern_and_keeps_vector_path(self):
        source = b'''<svg xmlns="http://www.w3.org/2000/svg"><defs><pattern id="p"><image href="data:image/png;base64,AA=="/></pattern></defs><path d="M0 0 L10 0 L10 10 Z" style="fill:url(#p)"/></svg>'''
        result = build_path_only_svg(source)
        self.assertIn(b"<path", result)
        self.assertIn(b'fill="#ffffff"', result)
        self.assertNotIn(b"pattern", result)
        self.assertNotIn(b"<image", result)

    def test_rejects_multiple_paths(self):
        source = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/><path d="M1 1"/></svg>'
        with self.assertRaisesRegex(ValueError, "exactly one vector path"):
            build_path_only_svg(source)

    def test_rejects_missing_path_geometry(self):
        source = b'<svg xmlns="http://www.w3.org/2000/svg"><path/></svg>'
        with self.assertRaisesRegex(ValueError, "no geometry"):
            build_path_only_svg(source)

    def test_original_hero491_produces_a_pinned_size_path_mask(self):
        from scripts.hero491_fixed16_matrix_experiment import SVG_PATH, REFERENCE_PATH
        import base64
        svg = SVG_PATH.read_bytes()
        reference = base64.b64decode(REFERENCE_PATH.read_text(encoding="ascii").strip(), validate=True)
        report, mask = build_report(svg, reference)
        self.assertEqual((report["width"], report["height"]), (32, 32))
        self.assertEqual(len(mask[:8]), 8)
        self.assertEqual(report["classification"], "ffdec_svg_path_only_not_native_swf_shape_records")
        self.assertGreater(report["path_only_covered_pixels_alpha_gt_zero"], 0)
        self.assertEqual(
            report["reference_covered_pixels_alpha_gt_zero"]
            - report["missing_coverage_pixels"]
            + report["extra_coverage_pixels"],
            report["path_only_covered_pixels_alpha_gt_zero"],
        )


if __name__ == "__main__":
    unittest.main()

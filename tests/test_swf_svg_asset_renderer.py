import hashlib
import struct
import unittest
from pathlib import Path

from scripts.swf_svg_asset_renderer import render_svg_png


class SwfSvgAssetRendererTests(unittest.TestCase):
    def test_original_character_468_svg_renders_to_pinned_32px_png(self):
        fixture = Path(__file__).parent / "fixtures" / "swf_shapes" / "character_468.svg"
        svg = fixture.read_bytes()
        self.assertEqual(
            hashlib.sha256(svg).hexdigest(),
            "9437daac0e33e1a98c8fdea600c9271e7dde66755dc19555a41bfbf310271f41",
        )
        png = render_svg_png(svg, 32, 32)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), (32, 32))
        self.assertEqual(
            hashlib.sha256(png).hexdigest(),
            "5eb1dd4343e2c02e25289870badbef77e349299fe7939b78516097e401b60595",
        )

    def test_rejects_empty_input_and_invalid_dimensions(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            render_svg_png(b"", 32, 32)
        fixture = Path(__file__).parent / "fixtures" / "swf_shapes" / "character_468.svg"
        svg = fixture.read_bytes()
        for width, height in ((0, 32), (32, 0), (True, 32), (32, 4097)):
            with self.subTest(width=width, height=height):
                with self.assertRaises(ValueError):
                    render_svg_png(svg, width, height)

    def test_rejects_external_svg_references(self):
        cases = (
            b'<svg xmlns="http://www.w3.org/2000/svg"><image href="file:///etc/passwd"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.invalid/a.png"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><style>.x { fill: url(https://example.invalid/a.svg#x) }</style></svg>',
            b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg/>',
        )
        for svg in cases:
            with self.subTest(svg=svg):
                with self.assertRaises(ValueError):
                    render_svg_png(svg, 32, 32)

    def test_rejects_non_svg_or_malformed_xml(self):
        for svg in (b"<html/>", b"<svg><path></svg>"):
            with self.subTest(svg=svg):
                with self.assertRaises(ValueError):
                    render_svg_png(svg, 32, 32)


if __name__ == "__main__":
    unittest.main()

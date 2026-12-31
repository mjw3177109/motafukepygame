import io
import unittest

from PIL import Image

from scripts.hero491_bitmap_alpha_source import decode_source_png_rgba


def png_bytes(mode, color, *, transparency=None):
    image = Image.new(mode, (2, 1), color)
    output = io.BytesIO()
    save_options = {}
    if transparency is not None:
        save_options["transparency"] = transparency
    image.save(output, format="PNG", **save_options)
    return output.getvalue()


class SourcePngDecoderTests(unittest.TestCase):
    def test_rgb_png_is_normalized_to_opaque_rgba(self):
        width, height, rgba = decode_source_png_rgba(png_bytes("RGB", (10, 20, 30)))
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rgba, bytes((10, 20, 30, 255, 10, 20, 30, 255)))

    def test_rgba_png_preserves_alpha(self):
        width, height, rgba = decode_source_png_rgba(
            png_bytes("RGBA", (10, 20, 30, 77))
        )
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rgba, bytes((10, 20, 30, 77, 10, 20, 30, 77)))

    def test_grayscale_png_is_normalized_to_rgba(self):
        width, height, rgba = decode_source_png_rgba(png_bytes("L", 42))
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rgba, bytes((42, 42, 42, 255, 42, 42, 42, 255)))

    def test_grayscale_alpha_png_preserves_transparency(self):
        width, height, rgba = decode_source_png_rgba(png_bytes("LA", (42, 91)))
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rgba, bytes((42, 42, 42, 91, 42, 42, 42, 91)))

    def test_palette_png_transparency_is_preserved(self):
        image = Image.new("P", (2, 1))
        image.putpalette([10, 20, 30, 40, 50, 60] + [0] * 762)
        image.putdata([0, 1])
        output = io.BytesIO()
        image.save(output, format="PNG", transparency=bytes((0, 255)))
        width, height, rgba = decode_source_png_rgba(output.getvalue())
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rgba, bytes((10, 20, 30, 0, 40, 50, 60, 255)))

    def test_non_png_signature_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not a PNG"):
            decode_source_png_rgba(b"not-a-png")

    def test_non_bytes_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not a PNG"):
            decode_source_png_rgba(bytearray(b"\\x89PNG\\r\\n\\x1a\\n"))

    def test_dimensions_above_limit_are_rejected_before_pixel_decode(self):
        oversized = png_bytes_for_size(1001, 1000)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            decode_source_png_rgba(oversized)


def png_bytes_for_size(width, height):
    image = Image.new("RGB", (width, height), (1, 2, 3))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


if __name__ == "__main__":
    unittest.main()

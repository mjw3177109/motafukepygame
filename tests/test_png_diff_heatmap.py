import struct
import unittest
import zlib

from scripts.compare_png_rgba import decode_rgba_png
from scripts.render_png_diff_heatmap import build_diff_heatmap, encode_rgba_png


def _chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))


def _png(width, height, rgba):
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    rows = b"".join(b"\\x00" + rgba[y * width * 4:(y + 1) * width * 4]
                    for y in range(height))
    return (b"\\x89PNG\\r\\n\\x1a\\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(rows)) + _chunk(b"IEND", b""))


class DiffHeatmapTests(unittest.TestCase):
    def test_exact_pixels_are_transparent_and_differences_are_red(self):
        ref = _png(2, 1, bytes([10, 20, 30, 255, 0, 0, 0, 0]))
        got = _png(2, 1, bytes([10, 20, 30, 255, 5, 0, 0, 0]))
        width, height, pixels = build_diff_heatmap(ref, got)
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(pixels[:4], bytes([0, 0, 0, 0]))
        self.assertEqual(pixels[4:], bytes([5, 0, 0, 255]))

    def test_alpha_only_difference_is_visible(self):
        ref = _png(1, 1, bytes([20, 30, 40, 255]))
        got = _png(1, 1, bytes([20, 30, 40, 200]))
        self.assertEqual(build_diff_heatmap(ref, got)[2], bytes([55, 0, 0, 255]))

    def test_rejects_dimension_mismatch(self):
        with self.assertRaisesRegex(ValueError, "dimensions differ"):
            build_diff_heatmap(_png(1, 1, bytes(4)), _png(2, 1, bytes(8)))

    def test_encoder_round_trips_through_strict_decoder(self):
        raw = bytes([255, 0, 0, 255, 0, 0, 0, 0])
        encoded = encode_rgba_png(2, 1, raw)
        self.assertEqual(decode_rgba_png(encoded), (2, 1, raw))

    def test_encoder_rejects_wrong_byte_count(self):
        with self.assertRaisesRegex(ValueError, "byte length"):
            encode_rgba_png(1, 1, b"\\x00")


if __name__ == "__main__":
    unittest.main()

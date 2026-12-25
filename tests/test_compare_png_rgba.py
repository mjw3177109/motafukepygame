import struct
import unittest
import zlib

from scripts.compare_png_rgba import compare_rgba_pngs, decode_rgba_png


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


def _png(width: int, height: int, rgba: bytes, filter_type: int = 0) -> bytes:
    rows = []
    previous = bytes(width * 4)
    for y in range(height):
        row = rgba[y * width * 4:(y + 1) * width * 4]
        encoded = bytearray()
        for i, value in enumerate(row):
            left = row[i - 4] if i >= 4 else 0
            up = previous[i]
            upper_left = previous[i - 4] if i >= 4 else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            else:
                predictor = _paeth(left, up, upper_left)
            encoded.append((value - predictor) & 0xFF)
        rows.append(bytes([filter_type]) + bytes(encoded))
        previous = row
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(b"".join(rows))) + _chunk(b"IEND", b""))


class ComparePngRgbaTests(unittest.TestCase):
    def test_identical_images_are_exact(self):
        raw = bytes([10, 20, 30, 255, 0, 0, 0, 0])
        report = compare_rgba_pngs(_png(2, 1, raw), _png(2, 1, raw))
        self.assertTrue(report["exact_equal"])
        self.assertEqual(report["different_pixels"], 0)

    def test_reports_channel_and_alpha_differences_without_normalization(self):
        ref = _png(1, 1, bytes([10, 20, 30, 255]))
        got = _png(1, 1, bytes([12, 20, 35, 128]))
        report = compare_rgba_pngs(ref, got)
        self.assertFalse(report["exact_equal"])
        self.assertEqual(report["different_pixels"], 1)
        self.assertEqual(report["channel_deltas"]["r"]["max_abs_delta"], 2)
        self.assertEqual(report["channel_deltas"]["b"]["sum_abs_delta"], 5)
        self.assertEqual(report["channel_deltas"]["a"]["max_abs_delta"], 127)
        self.assertEqual(report["alpha"]["reference_opaque_pixels"], 1)
        self.assertEqual(report["alpha"]["actual_partial_pixels"], 1)

    def test_rejects_dimension_mismatch(self):
        with self.assertRaisesRegex(ValueError, "dimensions differ"):
            compare_rgba_pngs(_png(1, 1, bytes([0, 0, 0, 0])),
                              _png(2, 1, bytes(8)))

    def test_decodes_all_png_scanline_filters(self):
        raw = bytes([11, 22, 33, 44, 55, 66, 77, 88,
                     9, 19, 29, 39, 49, 59, 69, 79])
        for filter_type in range(5):
            with self.subTest(filter_type=filter_type):
                self.assertEqual(decode_rgba_png(_png(2, 2, raw, filter_type)),
                                 (2, 2, raw))

    def test_rejects_corrupt_chunk_crc(self):
        bad = bytearray(_png(1, 1, bytes([0, 0, 0, 0])))
        bad[-5] ^= 1
        with self.assertRaisesRegex(ValueError, "CRC"):
            decode_rgba_png(bytes(bad))


if __name__ == "__main__":
    unittest.main()

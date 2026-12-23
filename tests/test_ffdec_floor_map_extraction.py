import unittest
from pathlib import Path

from scripts.ffdec.extract_floor_maps import extract_floor

FIXTURE = Path(__file__).parent / "fixtures" / "floor00_actionsript_excerpt.as"
EXPECTED = [
    [1,20,20,20,20,13,20,20,20,20,1],
    [1,20,20,20,20,98,20,20,20,20,1],
    [1,20,20,20,20,0,20,20,20,20,1],
    [1,20,20,20,20,0,20,20,20,20,1],
    [1,20,20,20,20,0,20,20,20,20,1],
    [1,20,20,20,20,0,20,20,20,20,1],
    [1,1,20,20,20,0,20,20,20,1,1],
    [1,1,1,1,1,2,1,1,1,1,1],
    [19,1,19,1,0,24,0,1,19,1,19],
    [19,19,19,19,19,99,19,19,19,19,19],
    [19,19,19,19,19,0,19,19,19,19,19],
]


class FloorMapExtractionTests(unittest.TestCase):
    def test_extracts_original_floor00_grid_without_transposing(self):
        source = FIXTURE.read_text(encoding="utf-8")
        self.assertEqual(extract_floor(source, "00"), EXPECTED)
        self.assertEqual(len(extract_floor(source, "00")), 11)
        self.assertTrue(all(len(row) == 11 for row in extract_floor(source, "00")))

    def test_rejects_missing_duplicate_and_malformed_rows(self):
        source = FIXTURE.read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly one declaration"):
            extract_floor(source.replace("mt_line_00 = new Array(11);", ""), "00")
        with self.assertRaisesRegex(ValueError, "duplicate or out-of-range"):
            extract_floor(source + "mt_line_00[0] = new Array(1,1,1,1,1,1,1,1,1,1,1);", "00")
        with self.assertRaisesRegex(ValueError, "exactly 11 integer"):
            extract_floor(source.replace("new Array(1,20,20,20,20,13,20,20,20,20,1)", "new Array(1,2)"), "00")


if __name__ == "__main__":
    unittest.main()

import hashlib
import unittest
from scripts.ffdec.audit_floor00_display import (
    extract_function, audit_source, source_fingerprints, hero_selection_rules,
)

class Floor00DisplayAuditTests(unittest.TestCase):
    def test_extracts_balanced_function_body(self):
        source = 'function A() { var s = "}}"; if (true) { x(); } } function B() {}'
        self.assertEqual(extract_function(source, "A"), 'function A() { var s = "}}"; if (true) { x(); } }')

    def test_rejects_missing_function(self):
        with self.assertRaisesRegex(ValueError, "missing function"):
            extract_function("function B() {}", "A")

    def test_rejects_unterminated_function(self):
        with self.assertRaisesRegex(ValueError, "unterminated"):
            extract_function("function A() { if (true) { x(); }", "A")

    def test_rejects_unpinned_source_by_default(self):
        with self.assertRaisesRegex(ValueError, "normalized-text fingerprint mismatch"):
            audit_source("function SetLineDisplay() {} function CopyMovie() {}")

    def test_distinguishes_raw_and_lf_normalized_hashes(self):
        raw_hash, normalized_hash = source_fingerprints(b"first\r\nsecond\r\n")
        self.assertEqual(raw_hash, "f8e0f1568dd9254c3262d199d5dcfc9ff6d4855e18ec53a7176f9eab948ed93e")
        self.assertEqual(normalized_hash, hashlib.sha256(b"first\nsecond\n").hexdigest())
        self.assertNotEqual(raw_hash, normalized_hash)

    def test_records_direction_dependent_hero_markers(self):
        source = "".join([
            "if(arrow_id==0&&Number(eval(temp_num)[i][j])==99)",
            "else if(arrow_id==1&&Number(eval(temp_num)[i][j])==97)",
            "else if(arrow_id==2&&Number(eval(temp_num)[i][j])==98)",
            "else if(arrow_id==3&&Number(eval(temp_num)[i][j])==97)",
            "if(!(arrow_id==1&&Number(eval(temp_num)[i][j])==98))",
            "if(!(arrow_id==2&&Number(eval(temp_num)[i][j])==97))",
            "if(!(arrow_id==0&&Number(eval(temp_num)[i][j])==98))",
            "if(!(arrow_id==3&&Number(eval(temp_num)[i][j])==98))",
            "if(arrow_id==3){_root.mt_man._x=207+_root.Now_yid*32;_root.mt_man._y=47+_root.Now_xid*32;}",
        ])
        rules = hero_selection_rules(source)
        self.assertEqual(
            [(x["arrow_id"], x["tile_id"]) for x in rules["marker_to_hero"]],
            [(0, 99), (1, 97), (2, 98), (3, 97)],
        )
        self.assertEqual(
            [(x["arrow_id"], x["tile_id"]) for x in rules["suppressed_marker_cells"]],
            [(0, 98), (1, 98), (2, 97), (3, 98)],
        )
        self.assertTrue(rules["arrow_3_reposition"]["uses_stored_cell"])
        # FFDec audit passes whitespace-stripped source; direct callers may not.
        compact_rules = hero_selection_rules(source.replace("else if", "elseif"))
        self.assertEqual(compact_rules["marker_to_hero"], rules["marker_to_hero"])

    def test_rejects_missing_hero_direction_branch(self):
        with self.assertRaisesRegex(ValueError, "hero selection evidence missing"):
            hero_selection_rules("if(arrow_id==0&&Number(eval(temp_num)[i][j])==99)")

if __name__ == "__main__":
    unittest.main()

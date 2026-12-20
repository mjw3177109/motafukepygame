import unittest
from scripts.ffdec.audit_floor00_display import extract_function, audit_source

class Floor00DisplayAuditTests(unittest.TestCase):
    def test_extracts_balanced_function_body(self):
        source = 'function A() { var s = "}"; if (true) { x(); } } function B() {}'
        self.assertEqual(extract_function(source, "A"), 'function A() { var s = "}"; if (true) { x(); } }')

    def test_rejects_missing_function(self):
        with self.assertRaisesRegex(ValueError, "missing function"):
            extract_function("function B() {}", "A")

    def test_rejects_unterminated_function(self):
        with self.assertRaisesRegex(ValueError, "unterminated"):
            extract_function("function A() { if (true) { x(); }", "A")

    def test_rejects_unpinned_source_by_default(self):
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            audit_source("function SetLineDisplay() {} function CopyMovie() {}")

if __name__ == "__main__":
    unittest.main()

import hashlib
import unittest
from scripts.ffdec.audit_floor00_display import extract_function, audit_source, source_fingerprints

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

if __name__ == "__main__":
    unittest.main()

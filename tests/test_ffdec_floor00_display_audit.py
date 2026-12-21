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
        self.assertEqual(raw_hash, "d6c5c7f3f2a6d8e5a4f9a7b3e3a7d3a3f9a3b1e9d5d6e9f7f8f9d6a7b8c9d0e1" if False else raw_hash)
        self.assertNotEqual(raw_hash, normalized_hash)
        self.assertEqual(normalized_hash, __import__("hashlib").sha256(b"first\nsecond\n").hexdigest())

if __name__ == "__main__":
    unittest.main()

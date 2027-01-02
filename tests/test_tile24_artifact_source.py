"""Verify Tile 24 evidence against the original FFDec export artifact bytes."""
import hashlib
import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/floor00_tile24_action_evidence.json"


class Tile24ArtifactSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads(FIXTURE.read_text(encoding="utf-8"))
        export_root = os.environ.get("MOTA_FFDEC_EXPORT_DIR")
        if not export_root:
            raise RuntimeError("MOTA_FFDEC_EXPORT_DIR must point to the extracted FFDec artifact")
        cls.source_path = Path(export_root) / cls.evidence["source"]["path"]
        if not cls.source_path.is_file():
            raise FileNotFoundError(f"Original ActionScript source not found: {cls.source_path}")
        cls.source_bytes = cls.source_path.read_bytes()
        cls.source_text = cls.source_bytes.decode("utf-8-sig")
        cls.source_lines = cls.source_text.splitlines()

    def test_artifact_source_sha256_matches_fixture(self):
        actual = hashlib.sha256(self.source_bytes).hexdigest()
        self.assertEqual(actual, self.evidence["source"]["sha256"])

    def test_each_fixture_section_matches_exact_artifact_line_range(self):
        for name, section in self.evidence["sections"].items():
            with self.subTest(section=name):
                start = section["line_start"]
                expected = [line.lstrip() for line in section["lines"]]
                actual = [line.lstrip() for line in self.source_lines[start - 1 : start - 1 + len(expected)]]
                self.assertEqual(actual, expected, f"{name} differs from original FFDec export")

    def test_source_path_is_exact_and_present(self):
        self.assertEqual(
            self.evidence["source"]["path"],
            "resources/scripts/frame_4346/DoAction_2.as",
        )
        self.assertTrue(self.source_path.is_file())


if __name__ == "__main__":
    unittest.main()

"""Regression for source-pinned original modal dismissal and door cleanup statements."""
import json
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "data/original_modal_door_cleanup_evidence_v1.json"


class OriginalModalDoorCleanupEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_source_identity_and_independent_export_hashes_are_pinned(self):
        source = self.data["source"]
        self.assertEqual(source["swf_sha256"], "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9")
        self.assertEqual(source["audit_run_id"], 48704135321)
        self.assertEqual(source["artifact_id"], 16481704037)
        self.assertEqual(source["export_sha256"], "3c6de7a67bd0e02e57438ec13cbcd081f1a5487a981e1bb960f2e0872bdddb38")
        self.assertEqual(source["repeated_export_sha256"], source["export_sha256"])
        self.assertEqual(source["status"], "ffdec_source_excerpt_only_not_avm1_execution")

    def test_text_modal_cleanup_condition_and_effects_are_pinned(self):
        rows = {row["line"]: row["text"] for row in self.data["lifecycle"]}
        self.assertEqual(rows[1], "if(_root.Display_text == 2)")
        self.assertEqual(rows[3], '_root.DelMovie("_root.mt_display_text");')
        self.assertEqual(rows[4], "_root.Display_text = 0;")

    def test_door_cleanup_removes_coordinate_named_sprite_then_restores_gate(self):
        rows = {row["line"]: row["text"] for row in self.data["lifecycle"]}
        self.assertEqual(rows[22], "if(_root.Open_room == 2)")
        self.assertEqual(rows[24], 'temp_name = "_root.mt_m_" add _root.Last_x add "_" add _root.Last_y;')
        self.assertEqual(rows[25], "_root.DelMovie(temp_name);")
        self.assertEqual(rows[26], "_root.Open_room = 0;")
        self.assertEqual(rows[27], "_root.Now_key_flag = 1;")

    def test_directional_input_gate_requires_modal_flags_to_be_clear(self):
        rows = {row["line"]: row["text"] for row in self.data["input_gate"]}
        self.assertEqual(rows[2], "if(_root.Now_key_flag == 1 && _root.Display_list == 0 && _root.Display_jump == 0 && _root.Display_text == 0)")
        self.assertEqual(rows[4], "_root.Move_arrow(3);")

    def test_evidence_boundaries_do_not_infer_unobserved_timing(self):
        boundaries = self.data["boundaries"]
        self.assertTrue(any("does not establish which UI action" in item for item in boundaries))
        self.assertTrue(any("does not establish the complete door animation" in item for item in boundaries))
        self.assertTrue(any("no AVM1 execution" in item for item in boundaries))


if __name__ == "__main__":
    unittest.main()

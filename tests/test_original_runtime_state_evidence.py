"""Regression for source-pinned Frame 4346 state and key/door statements."""
import json
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "data/original_runtime_state_evidence_v1.json"

class OriginalRuntimeStateEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_source_identity_and_export_hashes_are_pinned(self):
        source = self.data["source"]
        self.assertEqual(source["swf_sha256"], "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9")
        self.assertEqual(source["audit_run_id"], 48704135321)
        self.assertEqual(source["artifact_id"], 16481704037)
        self.assertEqual(source["ffdec_export_sha256"], "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c")
        self.assertEqual(source["movement_handler_sha256"], "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034")
        self.assertEqual(source["status"], "ffdec_source_excerpt_only_not_avm1_execution")

    def test_initial_event_gates_and_hero_values_are_explicit(self):
        rows = {row["line"]: row["text"] for row in self.data["initialization"]}
        expected = {
            325: "Now_key_flag = 1;", 326: "Display_kill = 0;",
            327: "Display_buy = 0;", 330: "Display_text = 0;",
            331: "Display_list = 0;", 334: "Display_jump = 0;",
            337: "Open_room = 0;", 391: "Now_hp = 1000;",
            392: "Now_gong = 10;", 393: "Now_fang = 10;",
            394: "Now_money = 0;", 395: "Now_yellow = 0;",
            396: "Now_blue = 0;", 397: "Now_red = 0;",
            399: "Last_x = 0;", 400: "Last_y = 0;",
        }
        self.assertEqual(rows, expected)

    def test_key_pickup_and_yellow_door_source_transitions_are_pinned(self):
        rows = {row["line"]: row["text"] for row in self.data["movement_events"]}
        self.assertEqual(rows[353], "if(Number(eval(temp_lines)[temp_x][temp_y]) == 6)")
        self.assertEqual(rows[355], "_root.Now_key_flag = 0;")
        self.assertEqual(rows[356], "_root.Display_text = 1;")
        self.assertEqual(rows[362], "eval(temp_lines)[temp_x][temp_y] = 0;")
        self.assertEqual(rows[363], "_root.Now_yellow += 1;")
        self.assertEqual(rows[366], "if(Number(eval(temp_lines)[temp_x][temp_y]) == 2 && _root.Now_yellow > 0)")
        self.assertEqual(rows[369], "_root.Open_room = 1;")
        self.assertEqual(rows[373], "eval(temp_lines)[temp_x][temp_y] = 0;")
        self.assertEqual(rows[374], "_root.Last_x = temp_x;")
        self.assertEqual(rows[375], "_root.Last_y = temp_y;")
        self.assertEqual(rows[376], "_root.Now_yellow -= 1;")

    def test_evidence_does_not_claim_animation_or_runtime_parity(self):
        self.assertTrue(any("does not establish" in item for item in self.data["boundaries"]))
        self.assertTrue(any("does not execute AVM1" in item for item in self.data["boundaries"]))

if __name__ == "__main__":
    unittest.main()

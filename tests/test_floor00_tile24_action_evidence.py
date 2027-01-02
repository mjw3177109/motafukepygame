"""Regression tests for source-pinned Floor 00 Tile 24 ActionScript evidence."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SOURCE_SHA256 = "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
EXPECTED_SOURCE_PATH = "resources/scripts/frame_4346/DoAction_2.as"


class Floor00Tile24ActionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads(
            (ROOT / "tests/fixtures/floor00_tile24_action_evidence.json").read_text(encoding="utf-8")
        )
        cls.sections = cls.evidence["sections"]

    def text(self, name):
        return "\n".join(self.sections[name]["lines"])

    def test_source_provenance_is_pinned_and_not_runtime_approval(self):
        source = self.evidence["source"]
        self.assertEqual(source["path"], EXPECTED_SOURCE_PATH)
        self.assertEqual(source["sha256"], EXPECTED_SOURCE_SHA256)
        self.assertEqual(source["artifact_id"], 17634259422)
        self.assertEqual(source["workflow_run_id"], 51264360310)
        self.assertTrue(self.evidence["approval"]["static_source_verified"])
        self.assertFalse(self.evidence["approval"]["avm1_execution_verified"])
        self.assertFalse(self.evidence["approval"]["runtime_lifecycle_verified"])
        self.assertFalse(self.evidence["approval"]["visual_parity_verified"])

    def test_tile24_uses_sister_instance_at_map_cell_depth_and_position(self):
        text = self.text("placement")
        self.assertIn('else if(base_name == "mt_24")', text)
        self.assertIn('_root.CopyMovie("mt_24","mt_sister",500 + (i + 1) * 11 + j + 1,207 + j * 32,47 + i * 32);', text)
        self.assertIn("_root.mt_man_x = i;", text)
        self.assertIn("_root.mt_man_y = j;", text)

    def test_tile24_cleanup_deletes_special_sister_instance(self):
        text = self.text("cleanup")
        self.assertIn('temp_name1 = "mt_sister";', text)
        self.assertIn("_root.DelMovie(temp_name1);", text)

    def test_first_visit_dialogue_locks_input_and_sets_display_guard(self):
        text = self.text("first_dialogue")
        self.assertIn("_root.Display_say[0] == 0", text)
        self.assertIn("_root.Now_key_flag = 0;", text)
        self.assertIn("_root.Display_say[0] = 1;", text)
        self.assertIn('_root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);', text)

    def test_changed_relationship_branch_records_reward_and_game_flag(self):
        text = self.text("changed_relationship_branch")
        self.assertIn("_root.mt_changes == 1 && _root.my_love == 0", text)
        self.assertIn('_root.mtsay_001.gotoAndPlay("say_three");', text)
        self.assertIn("_root.mt_GetMoney[0] = 1;", text)
        self.assertIn("_root.mt_changes = 0;", text)
        self.assertIn("_root.mt_LastGame_ID = 1;", text)

    def test_love_branch_selects_dialogue_and_mutates_floor20_map(self):
        text = self.text("love_branch")
        self.assertIn("_root.my_love == 1", text)
        self.assertIn('_root.mtsay_001.gotoAndPlay("say_four");', text)
        self.assertIn('_root.mtsay_001.gotoAndPlay("say_two");', text)
        self.assertIn("_root.mt_line_20[7][5] = 13;", text)
        self.assertIn("_root.my_love = 0;", text)

    def test_floor22_dialogue_depends_on_all_three_money_flags(self):
        text = self.text("floor22_branch")
        self.assertIn("_root.Now_line == 22", text)
        self.assertIn("_root.mt_GetMoney[0]) == 1", text)
        self.assertIn("_root.mt_GetMoney[1]) == 1", text)
        self.assertIn("_root.mt_GetMoney[2]) == 1", text)
        self.assertIn('_root.mtsay_001.gotoAndPlay("say_six");', text)
        self.assertIn('_root.mtsay_001.gotoAndPlay("say_five");', text)


if __name__ == "__main__":
    unittest.main()

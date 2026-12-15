"""Pin original FFDec Move_arrow monster dispatch; static evidence, not AVM1 execution."""
import hashlib
from pathlib import Path
import re
import unittest

FIXTURE = Path(__file__).parent / "fixtures" / "move_arrow_monster_branch.as"
EXPECTED_SHA256 = "67289cad93d3adc81d7548979f6bebb41eb8b6f795d3399cfcd2c25a7c8075a0"


class OriginalMoveArrowMonsterBranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = FIXTURE.read_text(encoding="utf-8")

    def test_excerpt_is_pinned_to_repeat_ffdec_export(self):
        self.assertEqual(hashlib.sha256(self.source.encode()).hexdigest(), EXPECTED_SHA256)

    def test_monster_tile_domain_and_id_mapping_are_source_anchored(self):
        self.assertRegex(self.source, r"\)\s*>=\s*40\s*&&.*?\)\s*<=\s*70\s*\|\|.*?==\s*188\s*\|\|.*?==\s*198")
        self.assertIn("tmp_boss = Number(eval(temp_lines)[temp_x][temp_y]) - 40;", self.source)
        self.assertIn("tmp_boss = 31;", self.source)
        self.assertIn("tmp_boss = 32;", self.source)
        self.assertEqual(58 - 40, 18)

    def test_early_boss_side_effect_precedes_encounter_gate(self):
        early = self.source.index("if(tmp_boss == 19 && _root.Now_line < 22)")
        gate = self.source.index("if(_root.boss_man[tmp_boss][2] == _root.Now_gong")
        self.assertLess(early, gate)
        self.assertIn("_root.boss_kills = 1;", self.source[early:gate])

    def test_success_only_sets_input_and_battle_locks_and_captures_target(self):
        success = self.source.index("else\n      {\n         temp_names = \"mt_\" add eval(temp_lines)[temp_x][temp_y];")
        self.assertIn("_root.Now_key_flag = 0;", self.source[success:])
        self.assertIn("_root.Display_kill = 1;", self.source[success:])
        self.assertIn("_root.Now_boss_x = temp_x;", self.source[success:])
        self.assertIn("_root.Now_boss_y = temp_y;", self.source[success:])

    def test_special_pre_battle_hp_effects_are_bound_to_exact_tiles(self):
        expected = {60:"_root.Now_hp -= 100;",52:"_root.Now_hp -= 300;",50:"_root.Now_hp -= int(_root.Now_hp / 4);",57:"_root.Now_hp -= int(_root.Now_hp / 3);"}
        for tile, statement in expected.items():
            with self.subTest(tile=tile):
                block = re.search(r"case " + str(tile) + r":([\s\S]*?)(?=\n\s*(?:case |}))", self.source)
                self.assertIsNotNone(block)
                self.assertIn(statement, block.group(1))


if __name__ == "__main__":
    unittest.main()

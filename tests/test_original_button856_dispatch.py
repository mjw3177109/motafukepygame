import re
import unittest
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


class OriginalButton856DispatchTests(unittest.TestCase):
    """Source-level regression from the original SWF's FFDec export.

    This verifies the exported dispatch branches, not Flash runtime parity.
    """

    @classmethod
    def setUpClass(cls):
        cls.up = (FIXTURES / "original_button856_up.as").read_text(encoding="utf-8")
        cls.down = (FIXTURES / "original_button856_down.as").read_text(encoding="utf-8")

    def test_gameplay_movement_requires_all_original_ui_guards(self):
        guard = r"Now_key_flag\s*==\s*1\s*&&\s*_root\.Display_list\s*==\s*0\s*&&\s*_root\.Display_jump\s*==\s*0\s*&&\s*_root\.Display_text\s*==\s*0"
        self.assertRegex(self.up, guard)
        self.assertRegex(self.down, guard)
        self.assertIn("_root.Move_arrow(3)", self.up)
        self.assertIn("_root.Move_arrow(4)", self.down)

    def test_shop_navigation_has_original_bounds_and_step(self):
        self.assertIn("_root.mt_buy_list.now_case_id > 1", self.up)
        self.assertIn("_root.mt_buy_list.now_case_id < 4", self.down)
        self.assertIn("_root.mt_buy_list.moves._y -= 30", self.up)
        self.assertIn("_root.mt_buy_list.moves._y += 30", self.down)
        self.assertIn('_root.PlaySound("music_10")', self.up)
        self.assertIn('_root.PlaySound("music_10")', self.down)

    def test_jump_selection_wraps_at_original_limits(self):
        self.assertIn("_root.mt_line_jump.now_move_id == 0", self.up)
        self.assertIn("_root.mt_line_jump.now_move_id = 20", self.up)
        self.assertIn("_root.mt_line_jump.now_move_id == 21", self.down)
        self.assertIn("_root.mt_line_jump.now_move_id = 1", self.down)
        self.assertIn('_root.PlaySound("music_11")', self.up)
        self.assertIn('_root.PlaySound("music_11")', self.down)

    def test_jump_grid_has_original_row_transition_cases(self):
        for value in (7, 14):
            self.assertRegex(self.up, rf"now_move_id\s*==\s*{value}\b")
        for value in (8, 15):
            self.assertRegex(self.down, rf"now_move_id\s*==\s*{value}\b")
        self.assertIn("move_x * 2", self.up)
        self.assertIn("move_x * 2", self.down)


if __name__ == "__main__":
    unittest.main()

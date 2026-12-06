import unittest

from core.button856_navigation import (
    step_jump_selection,
    step_shop_selection,
)


class Button856NavigationModelTests(unittest.TestCase):
    """Executable transition vectors derived from the pinned FFDec fixtures."""

    def test_shop_bounds_and_30_pixel_step(self):
        self.assertEqual(
            step_shop_selection(2, 100, "up"),
            {"index": 1, "y": 70, "sound": "music_10", "moved": True},
        )
        self.assertEqual(
            step_shop_selection(3, 100, "down"),
            {"index": 4, "y": 130, "sound": "music_10", "moved": True},
        )
        self.assertEqual(
            step_shop_selection(1, 100, "up"),
            {"index": 1, "y": 100, "sound": None, "moved": False},
        )
        self.assertEqual(
            step_shop_selection(4, 100, "down"),
            {"index": 4, "y": 100, "sound": None, "moved": False},
        )

    def test_jump_wraps_both_ends_with_original_offsets(self):
        self.assertEqual(
            step_jump_selection(1, 50, 60, 12, "up"),
            {"index": 20, "x": 74, "y": 210, "sound": "music_11", "moved": True},
        )
        self.assertEqual(
            step_jump_selection(20, 50, 60, 12, "down"),
            {"index": 1, "x": 26, "y": -90, "sound": "music_11", "moved": True},
        )

    def test_jump_special_row_transitions(self):
        self.assertEqual(
            step_jump_selection(8, 50, 60, 12, "up"),
            {"index": 7, "x": 38, "y": 240, "sound": "music_11", "moved": True},
        )
        self.assertEqual(
            step_jump_selection(7, 50, 60, 12, "down"),
            {"index": 8, "x": 62, "y": -120, "sound": "music_11", "moved": True},
        )
        self.assertEqual(
            step_jump_selection(15, 50, 60, 12, "up")["x"], 38,
        )
        self.assertEqual(
            step_jump_selection(14, 50, 60, 12, "down")["x"], 62,
        )

    def test_ordinary_jump_step_changes_only_y(self):
        self.assertEqual(
            step_jump_selection(10, 50, 60, 12, "up"),
            {"index": 9, "x": 50, "y": 30, "sound": "music_11", "moved": True},
        )
        self.assertEqual(
            step_jump_selection(10, 50, 60, 12, "down"),
            {"index": 11, "x": 50, "y": 90, "sound": "music_11", "moved": True},
        )

    def test_invalid_indices_and_directions_fail_closed(self):
        for call in (
            lambda: step_shop_selection(0, 0, "up"),
            lambda: step_shop_selection(5, 0, "down"),
            lambda: step_jump_selection(0, 0, 0, 1, "up"),
            lambda: step_jump_selection(21, 0, 0, 1, "down"),
            lambda: step_jump_selection(1, 0, 0, 1, "left"),
        ):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()

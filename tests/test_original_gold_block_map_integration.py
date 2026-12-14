"""Exercise Tile 39 against the pinned original floor matrix, not a synthetic grid."""
import json
import unittest
from pathlib import Path

from core.movement_probe import step_move_arrow

ROOT = Path(__file__).resolve().parents[1]
FLOORS_PATH = ROOT / "data" / "original_floors.json"

# Four gold blocks surround the original Floor 22 central landing (tile 98).
# Flash arrow IDs: 1=left, 2=right, 3=up, 4=down.
FLOOR_22_GOLD_CASES = (
    (4, 5, 3),
    (5, 4, 1),
    (5, 6, 2),
    (6, 5, 4),
)


class OriginalGoldBlockMapIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(FLOORS_PATH.read_text(encoding="utf-8"))
        cls.floors = cls.payload["floors"]

    def test_original_floor22_contains_the_four_source_map_gold_blocks(self):
        grid = self.floors["22"]
        self.assertEqual(grid[5][5], 98)
        for row, col, _arrow in FLOOR_22_GOLD_CASES:
            self.assertEqual(grid[row][col], 39)
        all_gold = [
            (floor, row, col)
            for floor, matrix in self.floors.items()
            for row, line in enumerate(matrix)
            for col, tile in enumerate(line)
            if tile == 39
        ]
        self.assertEqual(len(all_gold), 11)
        self.assertEqual(
            [item for item in all_gold if item[0] == "22"],
            [("22", 4, 5), ("22", 5, 4), ("22", 5, 6), ("22", 6, 5)],
        )

    def test_real_floor22_gold_blocks_add_300_clear_only_target_and_keep_hero(self):
        original = self.floors["22"]
        for row, col, arrow in FLOOR_22_GOLD_CASES:
            with self.subTest(row=row, col=col, arrow=arrow):
                state = {
                    "floor_id": "22",
                    "grid": [line[:] for line in original],
                    "row": 5,
                    "col": 5,
                    "hp": 1000,
                    "attack": 10,
                    "defense": 10,
                    "money": 0,
                    "keys": {"yellow": 0, "blue": 0, "red": 0},
                }
                before = [line[:] for line in state["grid"]]
                result = step_move_arrow(state, arrow)
                after = result["state"]
                self.assertEqual(result["event"], "pickup_money_300")
                self.assertEqual(after["money"], 300)
                self.assertEqual((after["row"], after["col"]), (5, 5))
                self.assertEqual(after["grid"][row][col], 0)
                self.assertEqual(after["grid"][5][5], 98)
                changed = [
                    (r, c)
                    for r in range(11)
                    for c in range(11)
                    if before[r][c] != after["grid"][r][c]
                ]
                self.assertEqual(changed, [(row, col)])
                # The function is a pure transition: the supplied source map is untouched.
                self.assertEqual(state["grid"], before)


if __name__ == "__main__":
    unittest.main()

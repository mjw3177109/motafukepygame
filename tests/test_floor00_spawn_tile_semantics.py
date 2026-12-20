import unittest
from tools.audit_floor00_spawn_tile_semantics import audit_fixture, audit_floor00_spawn_tile_semantics, FIXTURE

class Floor00SpawnTileSemanticsTests(unittest.TestCase):
    def test_source_pins_only_four_walkable_tile_ids(self):
        result = audit_fixture()
        self.assertEqual(result["walkable_tile_ids"], [0, 97, 98, 99])
        self.assertFalse(result["tile19_in_walkable_guard"])
        self.assertFalse(result["tile24_in_walkable_guard"])

    def test_tile24_is_four_independent_story_event_guards(self):
        result = audit_fixture()
        self.assertEqual(result["tile24_independent_event_guards"], 4)
        self.assertTrue(result["tile24_locks_input"])

    def test_missing_walkable_tile_guard_fails_closed(self):
        source = FIXTURE.read_text(encoding="utf-8").replace("== 97 ||", "== 96 ||")
        with self.assertRaisesRegex(ValueError, "walkable tile guard"):
            audit_floor00_spawn_tile_semantics(source)

    def test_missing_tile24_branch_fails_closed(self):
        source = FIXTURE.read_text(encoding="utf-8").replace(
            "if(Number(eval(temp_lines)[temp_x][temp_y]) == 24 && _root.Display_say[0] == 0)",
            "if(Number(eval(temp_lines)[temp_x][temp_y]) == 25 && _root.Display_say[0] == 0)")
        with self.assertRaisesRegex(ValueError, "four independent Tile 24"):
            audit_floor00_spawn_tile_semantics(source)

if __name__ == "__main__":
    unittest.main()

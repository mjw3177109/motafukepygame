"""Tests for the narrow reset/step adapter; not a full-game parity claim."""
import json
import unittest

from core.game_runtime import GameRuntime, InputBlockedError
from core.movement_probe import UnsupportedTileError
from core.initial_floor_loader import (
    EXPECTED_SWF_SHA256, EXPECTED_ACTIONSCRIPT_SHA256, EXPECTED_RENDERER_SHA256,
)

OPEN_GATE = {
    "Now_key_flag": 1,
    "Display_list": 0,
    "Display_jump": 0,
    "Display_text": 0,
}


def floor_payload(target=0):
    grid = [[1] * 11 for _ in range(11)]
    grid[9][5] = 99
    grid[9][6] = target
    return json.dumps({
        "schema_version": 1,
        "source": {
            "swf_sha256": EXPECTED_SWF_SHA256,
            "actionscript_sha256": EXPECTED_ACTIONSCRIPT_SHA256,
            "renderer_actionscript_sha256": EXPECTED_RENDERER_SHA256,
        },
        "floors": {"00": grid},
    })


class GameRuntimeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.game = GameRuntime()
        self.initial = self.game.reset(
            floor_payload(), {"hp": 1000, "attack": 10, "defense": 10}
        )

    def test_reset_uses_spawn_and_explicit_stats(self):
        self.assertEqual((self.initial["row"], self.initial["col"]), (9, 5))
        self.assertEqual(self.initial["hp"], 1000)
        self.assertEqual(self.initial["money"], 0)
        self.assertEqual(self.initial["keys"], {"yellow": 0, "blue": 0, "red": 0})

    def test_step_returns_state_event_and_exact_cell_delta(self):
        result = self.game.step(2, OPEN_GATE)
        self.assertEqual(result["event"], "move")
        self.assertEqual((result["state"]["row"], result["state"]["col"]), (9, 6))
        self.assertEqual(result["changed_cells"], [
            {"row": 9, "col": 5, "before": 99, "after": 0}
        ])
        self.assertIs(result["terminal"], False)


    def test_button856_gate_blocks_each_flag_without_mutating_world(self):
        for key, value in (
            ("Now_key_flag", 0),
            ("Display_list", 1),
            ("Display_jump", 1),
            ("Display_text", 1),
        ):
            flags = dict(OPEN_GATE)
            flags[key] = value
            before = self.game.state
            with self.subTest(flag=key), self.assertRaises(InputBlockedError):
                self.game.step(2, flags)
            self.assertEqual(self.game.state, before)

    def test_button856_gate_rejects_missing_and_coerced_flags(self):
        for flags in ({}, None, {**OPEN_GATE, "Display_text": True},
                      {**OPEN_GATE, "Display_list": 0.5}):
            before = self.game.state
            with self.subTest(flags=flags), self.assertRaises(InputBlockedError):
                self.game.step(2, flags)
            self.assertEqual(self.game.state, before)

    def test_unsupported_tile_is_fail_closed_and_state_is_unchanged(self):
        self.game.reset(floor_payload(13), {"hp": 1000, "attack": 10, "defense": 10})
        before = self.game.state
        with self.assertRaises(UnsupportedTileError):
            self.game.step(2, OPEN_GATE)
        self.assertEqual(self.game.state, before)

    def test_reset_rejects_implicit_or_unsafe_stats(self):
        with self.assertRaises(ValueError):
            self.game.reset(floor_payload(), {"hp": 1000, "attack": 10})
        with self.assertRaises(ValueError):
            self.game.reset(floor_payload(), {
                "hp": True, "attack": 10, "defense": 10
            })

    def test_reset_rejects_stats_that_differ_from_original_initialization(self):
        for stats in (
            {"hp": 1200, "attack": 10, "defense": 10},
            {"hp": 1000, "attack": 11, "defense": 10},
            {"hp": 1000, "attack": 10, "defense": 11},
        ):
            with self.subTest(stats=stats), self.assertRaisesRegex(
                ValueError, "original Now_hp/Now_gong/Now_fang"
            ):
                self.game.reset(floor_payload(), stats)

    def test_reset_accepts_integral_float_stats_and_rejects_fractional_values(self):
        state = self.game.reset(
            floor_payload(), {"hp": 1000.0, "attack": 10.0, "defense": 10.0}
        )
        self.assertEqual((state["hp"], state["attack"], state["defense"]), (1000, 10, 10))
        self.assertTrue(all(type(state[key]) is int for key in ("hp", "attack", "defense")))
        for bad in (
            {"hp": 1000.5, "attack": 10, "defense": 10},
            {"hp": True, "attack": 10, "defense": 10},
            {"hp": float("inf"), "attack": 10, "defense": 10},
        ):
            with self.subTest(stats=bad), self.assertRaises(ValueError):
                self.game.reset(floor_payload(), bad)

    def test_step_before_reset_is_rejected(self):
        fresh = GameRuntime()
        with self.assertRaises(RuntimeError):
            fresh.step(2, OPEN_GATE)

    def test_gold_block_adds_300_and_clears_tile_without_moving_hero(self):
        self.game.reset(floor_payload(39), {"hp": 1000, "attack": 10, "defense": 10})
        result = self.game.step(2, OPEN_GATE)
        self.assertEqual(result["event"], "pickup_money_300")
        self.assertEqual(result["state"]["money"], 300)
        self.assertEqual((result["state"]["row"], result["state"]["col"]), (9, 5))
        self.assertEqual(result["changed_cells"], [
            {"row": 9, "col": 6, "before": 39, "after": 0}
        ])
        self.assertEqual(self.game.state["money"], 300)

    def test_shop_uses_source_initialized_money_and_rejects_caller_seed(self):
        result = self.game.apply_shop(3, 1)
        self.assertEqual(result["state"]["money"], 0)
        self.assertEqual(result["event"]["kind"], "insufficient_funds")
        self.assertEqual(self.game.state, result["state"])
        before = self.game.state
        with self.assertRaisesRegex(ValueError, "current runtime balance"):
            self.game.apply_shop(3, 1, money=200)
        self.assertEqual(self.game.state, before)
        closed = self.game.apply_shop(3, 4)
        self.assertEqual(closed["transition"], "gotoAndPlay:end")
        self.assertEqual(closed["state"]["money"], 0)


if __name__ == "__main__":
    unittest.main()

"""Cross-runtime regression for source-initialized Now_money and shop calls."""
import json
import subprocess
import unittest

from core.game_runtime import GameRuntime
from core.initial_floor_loader import (
    EXPECTED_SWF_SHA256,
    EXPECTED_ACTIONSCRIPT_SHA256,
    EXPECTED_RENDERER_SHA256,
)


def fixture_payload():
    grid = [[1] * 11 for _ in range(11)]
    grid[5][5] = 99
    return {
        "schema_version": 1,
        "source": {
            "swf_sha256": EXPECTED_SWF_SHA256,
            "actionscript_sha256": EXPECTED_ACTIONSCRIPT_SHA256,
            "renderer_actionscript_sha256": EXPECTED_RENDERER_SHA256,
        },
        "floors": {"00": grid},
    }


class GameRuntimeShopCrossRuntimeTests(unittest.TestCase):
    def test_reset_uses_source_initial_money_and_shop_cannot_seed_balance(self):
        payload = fixture_payload()
        stats = {"hp": 1000, "attack": 10, "defense": 10}
        python_game = GameRuntime()
        reset = python_game.reset(json.dumps(payload), stats)
        self.assertEqual(reset["money"], 0)

        before = python_game.state
        insufficient = python_game.apply_shop(3, 1)
        self.assertEqual(insufficient["event"]["kind"], "insufficient_funds")
        self.assertEqual(insufficient["state"]["money"], 0)
        with self.assertRaisesRegex(ValueError, "current runtime balance"):
            python_game.apply_shop(3, 1, money=200)
        self.assertEqual(python_game.state, insufficient["state"])

        closed = python_game.apply_shop(3, 4)
        self.assertEqual(closed["transition"], "gotoAndPlay:end")
        self.assertEqual(closed["state"]["money"], 0)

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {payload, stats} = JSON.parse(input);
const game = new GameRuntime();
const reset = game.reset(payload, stats);
const insufficient = game.applyShop(3, 1);
let staleRejected = false;
try { game.applyShop(3, 1, {money: 200}); } catch { staleRejected = true; }
if (!staleRejected) throw new Error('caller must not seed Now_money');
const closed = game.applyShop(3, 4);
process.stdout.write(JSON.stringify({reset, insufficient, closed, final: game.state}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"payload": payload, "stats": stats}),
            text=True, capture_output=True, check=True,
        )
        actual = json.loads(completed.stdout)
        expected = {
            "reset": reset,
            "insufficient": insufficient,
            "closed": closed,
            "final": python_game.state,
        }
        self.assertEqual(actual, expected)
        self.assertEqual(before["money"], 0)

    def test_zero_key_exchanges_remain_rejected_in_both_runtimes(self):
        payload = fixture_payload()
        stats = {"hp": 1000, "attack": 10, "defense": 10}
        vectors = [
            {"frame": 5, "case_id": 1, "kind": "insufficient_key"},
            {"frame": 5, "case_id": 2, "kind": "insufficient_key"},
            {"frame": 5, "case_id": 3, "kind": "insufficient_key"},
            {"frame": 5, "case_id": 4, "kind": "shop_closed"},
        ]
        python_results = []
        for vector in vectors:
            game = GameRuntime()
            game.reset(json.dumps(payload), stats)
            result = game.apply_shop(vector["frame"], vector["case_id"])
            self.assertEqual(result["event"]["kind"], vector["kind"])
            python_results.append({"result": result, "final": game.state})

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {payload, stats, vectors} = JSON.parse(input);
const results = vectors.map(v => {
  const game = new GameRuntime();
  game.reset(payload, stats);
  const result = game.applyShop(v.frame, v.case_id);
  if (result.event.kind !== v.kind) throw new Error('unexpected event');
  return {result, final: game.state};
});
process.stdout.write(JSON.stringify(results));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"payload": payload, "stats": stats, "vectors": vectors}),
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(completed.stdout), python_results)


    def test_frame2_purchase_uses_source_initialized_zero_balance_in_both_runtimes(self):
        payload = fixture_payload()
        stats = {"hp": 1000, "attack": 10, "defense": 10}
        python_game = GameRuntime()
        reset = python_game.reset(json.dumps(payload), stats)
        self.assertEqual(reset["money"], 0)
        before = python_game.state
        python_result = python_game.apply_shop(2, 1)
        self.assertEqual(python_result["event"], {
            "kind": "insufficient_funds", "sound_id": "music_09", "case_id": 1
        })
        self.assertEqual(python_result["state"], before)
        self.assertEqual(python_game.state, before)

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {payload, stats} = JSON.parse(input);
const game = new GameRuntime();
const reset = game.reset(payload, stats);
const before = game.state;
const result = game.applyShop(2, 1);
process.stdout.write(JSON.stringify({reset, before, result, final: game.state}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"payload": payload, "stats": stats}),
            text=True, capture_output=True, check=True,
        )
        actual = json.loads(completed.stdout)
        expected = {
            "reset": reset,
            "before": before,
            "result": python_result,
            "final": python_game.state,
        }
        self.assertEqual(actual, expected)
        self.assertEqual(actual["result"]["event"]["sound_id"], "music_09")
        self.assertEqual(actual["final"]["money"], 0)


if __name__ == "__main__":
    unittest.main()

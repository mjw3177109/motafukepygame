"""End-to-end parity for the narrow GameRuntime shop-call path.

The test compares Python and JavaScript adapters only. Shop source observations
are pinned separately; this does not execute AVM1 or claim Flash parity.
"""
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
    def test_purchase_and_close_sequence_matches_python_and_javascript(self):
        payload = fixture_payload()
        stats = {"hp": 1000, "attack": 10, "defense": 10}

        python_game = GameRuntime()
        python_reset = python_game.reset(json.dumps(payload), stats)
        first = python_game.apply_shop(3, 1, money=200)
        before_stale = python_game.state
        with self.assertRaisesRegex(ValueError, "current runtime balance"):
            python_game.apply_shop(3, 1, money=200)
        self.assertEqual(python_game.state, before_stale)
        second = python_game.apply_shop(3, 4, money=100)

        expected = {
            "reset": python_reset,
            "first": first,
            "second": second,
            "final": python_game.state,
        }

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {payload, stats} = JSON.parse(input);
const game = new GameRuntime();
const reset = game.reset(payload, stats);
const first = game.applyShop(3, 1, {money: 200});
const beforeStale = game.state;
let staleRejected = false;
try { game.applyShop(3, 1, {money: 200}); } catch { staleRejected = true; }
if (!staleRejected) throw new Error('stale balance was not rejected');
if (JSON.stringify(game.state) !== JSON.stringify(beforeStale)) {
  throw new Error('rejected stale balance mutated runtime state');
}
const second = game.applyShop(3, 4, {money: 100});
process.stdout.write(JSON.stringify({
  reset, first, second, final: game.state
}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"payload": payload, "stats": stats}),
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(completed.stdout), expected)
        self.assertEqual(first["state"]["money"], 100)
        self.assertEqual(first["state"]["hp"], 5000)
        self.assertEqual(second["transition"], "gotoAndPlay:end")
        self.assertEqual(expected["final"]["money"], 100)


    def test_all_audited_shop_options_through_both_stateful_runtimes(self):
        payload = fixture_payload()
        stats = {"hp": 1000, "attack": 10, "defense": 10}
        vectors = []
        for frame in (3, 5):
            for case_id in (1, 2, 3, 4):
                vectors.append({
                    "frame": frame,
                    "case_id": case_id,
                    "money": 200 if frame == 3 else 0,
                    "keys": {"yellow": 1, "blue": 1, "red": 1},
                })

        python_results = []
        for vector in vectors:
            game = GameRuntime()
            game.reset(json.dumps(payload), stats)
            # Seed the same explicit balance that the JS runtime receives.
            result = game.apply_shop(
                vector["frame"], vector["case_id"], money=vector["money"]
            )
            python_results.append({
                "result": result,
                "final": game.state,
            })

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {payload, stats, vectors} = JSON.parse(input);
const results = vectors.map(vector => {
  const game = new GameRuntime();
  game.reset(payload, stats);
  const result = game.applyShop(vector.frame, vector.case_id, {
    money: vector.money
  });
  return {result, final: game.state};
});
process.stdout.write(JSON.stringify(results));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({
                "payload": payload, "stats": stats, "vectors": vectors
            }),
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(completed.stdout), python_results)
        self.assertEqual(len(python_results), 8)
        self.assertEqual(
            [item["result"]["event"]["kind"] for item in python_results],
            [
                "purchased", "purchased", "purchased", "shop_closed",
                "exchanged", "exchanged", "exchanged", "shop_closed",
            ],
        )


if __name__ == "__main__":
    unittest.main()

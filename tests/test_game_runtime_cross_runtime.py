"""Cross-check the stateful Python and JavaScript reset/step adapters.

This fixture verifies adapter parity for a deliberately narrow, source-pinned
movement-only path. It does not claim full Flash or game-mechanics parity.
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
    grid[5][6] = 0
    grid[4][6] = 0
    return {
        "schema_version": 1,
        "source": {
            "swf_sha256": EXPECTED_SWF_SHA256,
            "actionscript_sha256": EXPECTED_ACTIONSCRIPT_SHA256,
            "renderer_actionscript_sha256": EXPECTED_RENDERER_SHA256,
        },
        "floors": {"00": grid},
    }


class StatefulRuntimeCrossRuntimeTests(unittest.TestCase):
    def test_reset_and_step_trajectory_match_python_and_javascript(self):
        payload = fixture_payload()
        stats = {"hp": 1000.0, "attack": 10.0, "defense": 10.0}
        arrows = [2, 3, 4]
        open_gate = {"Now_key_flag": 1, "Display_list": 0, "Display_jump": 0, "Display_text": 0}

        python_game = GameRuntime()
        python_reset = python_game.reset(json.dumps(payload), stats)
        python_steps = [python_game.step(arrow, open_gate) for arrow in arrows]
        expected = {"reset": python_reset, "steps": python_steps}

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const { payload, stats, arrows } = JSON.parse(input);
const game = new GameRuntime();
const reset = game.reset(payload, stats);
const steps = arrows.map(arrow => game.step(arrow, {Now_key_flag: 1, Display_list: 0, Display_jump: 0, Display_text: 0}));
process.stdout.write(JSON.stringify({ reset, steps }));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"payload": payload, "stats": stats, "arrows": arrows}),
            text=True,
            capture_output=True,
            check=True,
        )
        actual = json.loads(completed.stdout)
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()

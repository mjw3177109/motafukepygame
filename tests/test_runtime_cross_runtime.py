"""Compare the stateful Python and JS runtimes on the committed original Floor 00."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime
from core.movement_probe import UnsupportedTileError

ROOT = Path(__file__).resolve().parents[1]
FLOOR_JSON = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
NODE = shutil.which("node")
NODE_RUNNER = r"""
import {readFileSync} from 'node:fs';
import {GameRuntime} from './web/game_runtime.mjs';

const payload = JSON.parse(readFileSync(0, 'utf8'));
const arrows = [1, 2, 3, 4];
const stats = {hp: 1000, attack: 10, defense: 10};
const OPEN_GATE = {
  Now_key_flag: 1, Display_list: 0, Display_jump: 0, Display_text: 0,
};
const output = arrows.map(arrow => {
  const game = new GameRuntime();
  const initial = game.reset(payload, stats);
  try {
    // The JavaScript adapter now enforces the original Button 856 modal gate.
    // Supply an explicitly open gate so this remains a movement-parity test.
    const result = game.step(arrow, OPEN_GATE);
    return {initial, result};
  } catch (error) {
    return {initial, error: error.message, state_after_error: game.state};
  }
});
process.stdout.write(JSON.stringify(output));
"""


class OriginalFloorRuntimeParityTests(unittest.TestCase):
    @unittest.skipUnless(NODE, "Node.js is required for Python/HTML5 runtime parity")
    def test_all_four_arrow_ids_match_on_committed_original_floor_00(self):
        payload = json.loads(FLOOR_JSON)
        stats = {"hp": 1000, "attack": 10, "defense": 10}
        expected = []
        for arrow in (1, 2, 3, 4):
            game = GameRuntime()
            initial = game.reset(FLOOR_JSON, stats)
            try:
                result = game.step(arrow)
            except UnsupportedTileError:
                expected.append({
                    "initial": initial,
                    "error": True,
                    "state_after_error": game.state,
                })
            else:
                expected.append({"initial": initial, "result": result})

        completed = subprocess.run(
            [NODE, "--input-type=module", "-e", NODE_RUNNER],
            cwd=ROOT,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
            timeout=20,
        )
        actual = json.loads(completed.stdout)
        normalized = []
        for item in actual:
            if "error" in item:
                normalized.append({
                    "initial": item["initial"],
                    "error": True,
                    "state_after_error": item["state_after_error"],
                })
            else:
                normalized.append({"initial": item["initial"], "result": item["result"]})
        self.assertEqual(normalized, expected)
        self.assertEqual(len(actual), 4)


if __name__ == "__main__":
    unittest.main()

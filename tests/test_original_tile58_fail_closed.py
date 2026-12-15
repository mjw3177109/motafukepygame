"""Keep the real Floor 22 Tile 58 fail-closed until original encounter gating is wired.

This regression deliberately does not treat an unsupported monster tile as empty
space or call the standalone combat adapter. It verifies no state mutation on
the normal step() path in both runtimes.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime
from core.movement_probe import UnsupportedTileError

ROOT = Path(__file__).resolve().parents[1]
FLOORS = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
STATS = {"hp": 1000, "attack": 10, "defense": 10}


class OriginalTile58FailClosedTests(unittest.TestCase):
    def test_real_floor22_tile58_rejects_without_mutating_python_or_browser_runtime(self):
        payload = json.loads(FLOORS)
        self.assertEqual(payload["floors"]["22"][5][8], 58)

        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 7, STATS)
        before = game.state
        with self.assertRaisesRegex(UnsupportedTileError, "tile 58"):
            game.step(2)
        self.assertEqual(game.state, before)

        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw = '';
for await (const chunk of process.stdin) raw += chunk;
const x = JSON.parse(raw);
const game = new GameRuntime();
game.loadFloorForReplay(x.floors, '22', 5, 7, x.stats);
const before = game.state;
let error = null;
try { game.step(2); } catch (e) { error = String(e.message); }
const after = game.state;
process.stdout.write(JSON.stringify({error, unchanged: JSON.stringify(before) === JSON.stringify(after)}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT,
            input=json.dumps({"floors": payload, "stats": STATS}),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        result = json.loads(completed.stdout)
        self.assertIn("tile 58", result["error"])
        self.assertTrue(result["unchanged"])


if __name__ == "__main__":
    unittest.main()

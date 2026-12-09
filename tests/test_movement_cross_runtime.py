"""Cross-runtime conformance for the currently verified Move_arrow subset.

Compare complete Python and JavaScript snapshots/events on the same JSON vectors.
Unsupported tiles must be rejected by both runtimes. This is not Flash parity.
"""
import json
import subprocess
import unittest
from copy import deepcopy
from pathlib import Path

from core.movement_probe import DELTAS, UnsupportedTileError, step_move_arrow

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "movement_probe_cases.json"

NODE_RUNNER = r"""
import {readFileSync} from 'node:fs';
import {stepMoveArrow, DELTAS} from './web/movement_probe.mjs';
const cases = JSON.parse(readFileSync(0, 'utf8'));
function makeState(c) {
  const [row,col] = c.start ?? [5,5];
  const grid = Array.from({length:11}, () => Array(11).fill(0));
  const [dr,dc] = DELTAS[c.arrow];
  const nr=row+dr, nc=col+dc;
  if (nr>=0 && nr<11 && nc>=0 && nc<11) grid[nr][nc]=c.tile;
  if (Object.hasOwn(c,'origin_tile')) grid[row][col]=c.origin_tile;
  return {grid,row,col,hp:1000,attack:10,defense:10,
    keys:{yellow:0,blue:0,red:0,...c.keys}};
}
const output = cases.map(c => {
  try { return {ok:true,result:stepMoveArrow(makeState(c),c.arrow)}; }
  catch (error) { return {ok:false,error:error.message}; }
});
process.stdout.write(JSON.stringify(output));
"""


def make_python_state(case):
    row, col = case.get("start", [5, 5])
    grid = [[0] * 11 for _ in range(11)]
    dr, dc = DELTAS[case["arrow"]]
    nr, nc = row + dr, col + dc
    if 0 <= nr < 11 and 0 <= nc < 11:
        grid[nr][nc] = case["tile"]
    if "origin_tile" in case:
        grid[row][col] = case["origin_tile"]
    keys = {"yellow": 0, "blue": 0, "red": 0}
    keys.update(case.get("keys", {}))
    return {"grid": grid, "row": row, "col": col, "hp": 1000,
            "attack": 10, "defense": 10, "keys": keys}


class CrossRuntimeMovementConformanceTests(unittest.TestCase):
    def test_python_and_javascript_return_identical_subset_results(self):
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", NODE_RUNNER],
            input=json.dumps(cases), text=True, capture_output=True,
            cwd=ROOT, check=True,
        )
        js_results = json.loads(completed.stdout)
        self.assertEqual(len(js_results), len(cases))
        for case, js in zip(cases, js_results):
            with self.subTest(case=case["name"]):
                state = make_python_state(case)
                before = deepcopy(state)
                try:
                    py = {"ok": True,
                          "result": step_move_arrow(state, case["arrow"])}
                except (UnsupportedTileError, ValueError) as error:
                    py = {"ok": False, "error": str(error)}
                self.assertEqual(py["ok"], js["ok"])
                if py["ok"]:
                    self.assertEqual(py["result"], js["result"])
                else:
                    self.assertTrue(js["error"])
                self.assertEqual(state, before, "Python input snapshot mutated")


if __name__ == "__main__":
    unittest.main()

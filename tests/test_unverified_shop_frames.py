"""Fail-closed guard for shop frames without pinned transaction semantics.

Only frames 2 and 4 have source-backed transaction vectors in the current
static fixture. Frames 3 and 5 may be present in the independent FFDec export
audit, but that does not authorize runtime rules for them.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from core.shop_transition_probe import step_shop

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_transactions_static.json"
BASE = {
    "gold": 1000, "hp": 100, "attack": 10, "defense": 10,
    "yellow_key": 0, "blue_key": 0, "red_key": 0,
}
NODE_SCRIPT = """
import {stepShop} from './web/shop_transition_probe.mjs';
const frames = [3, 5];
const results = [];
for (const frame of frames) {
  for (const option of [1, 2, 3, 4]) {
    try {
      stepShop({gold:1000,hp:100,attack:10,defense:10,
        yellow_key:0,blue_key:0,red_key:0}, frame, option);
      results.push({frame, option, rejected:false});
    } catch {
      results.push({frame, option, rejected:true});
    }
  }
}
process.stdout.write(JSON.stringify(results));
"""


class UnverifiedShopFrameTests(unittest.TestCase):
    def test_static_fixture_only_pins_frames_two_and_four(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(
            {row["frame"] for row in fixture["transactions"]},
            {2, 4},
        )
        self.assertEqual(
            {row["frame"] for row in fixture["exit"]},
            {2, 4},
        )
        self.assertEqual(
            set(fixture["raw_action_payloads"]["frames"]),
            {"2", "4"},
        )
        self.assertEqual(
            fixture["verification"],
            "static_actionscript_only_not_runtime_parity",
        )

    def test_python_probe_rejects_unverified_frames_three_and_five(self):
        for frame in (3, 5):
            for option in (1, 2, 3, 4):
                with self.subTest(frame=frame, option=option):
                    with self.assertRaises(ValueError):
                        step_shop(dict(BASE), frame, option)

    def test_javascript_probe_rejects_unverified_frames_three_and_five(self):
        self.assertIsNotNone(
            shutil.which("node"),
            "Node.js is required; do not silently skip the cross-runtime guard",
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", NODE_SCRIPT],
            cwd=ROOT, text=True, capture_output=True, timeout=20, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = json.loads(proc.stdout)
        self.assertEqual(len(results), 8)
        self.assertTrue(all(row["rejected"] for row in results), results)


if __name__ == "__main__":
    unittest.main()

"""Cross-runtime validation for malformed shop inputs and unmatched options.

An unmatched switch option is not a malformed API argument: static ActionScript
has no matching case, so both probes return an unchanged state. This is not a
Flash runtime or UI parity test.
"""
import copy
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from core.shop_transition_probe import step_shop

ROOT = Path(__file__).resolve().parents[1]
NODE = """
import {stepShop} from './web/shop_transition_probe.mjs';
const state = JSON.parse(process.argv[1]);
const frame = JSON.parse(process.argv[2]);
const option = JSON.parse(process.argv[3]);
try {
  console.log(JSON.stringify({accepted:true, result:stepShop(state, frame, option)}));
} catch (error) {
  console.log(JSON.stringify({accepted:false}));
}
"""
BASE = dict(gold=100, hp=100, attack=10, defense=10,
            yellow_key=0, blue_key=0, red_key=0)


@unittest.skipUnless(shutil.which("node"), "Node.js required for cross-runtime parity")
class ShopCrossRuntimeRejectionTest(unittest.TestCase):
    def run_node(self, state, frame, option):
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", NODE,
             json.dumps(state), json.dumps(frame), json.dumps(option)],
            cwd=ROOT, capture_output=True, text=True, check=True, timeout=15,
        )
        return json.loads(completed.stdout)

    def test_malformed_inputs_rejected_in_both_runtimes(self):
        cases = [
            ("negative gold", {**BASE, "gold": -1}, 2, 1),
            ("fractional hp", {**BASE, "hp": 1.5}, 2, 1),
            ("missing key", {k: v for k, v in BASE.items() if k != "red_key"}, 4, 1),
            ("unsafe integer", {**BASE, "attack": 9007199254740992}, 2, 2),
            ("boolean field", {**BASE, "gold": True}, 2, 1),
            ("invalid frame", BASE, 3, 1),
            ("boolean frame", BASE, True, 1),
            ("boolean option", BASE, 2, True),
            ("overflow", {**BASE, "hp": 9007199254740991}, 2, 1),
        ]
        for label, state, frame, option in cases:
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    step_shop(state, frame, option)
                self.assertFalse(self.run_node(state, frame, option)["accepted"])

    def test_unmatched_switch_options_are_noops_in_both_runtimes(self):
        for option in (0, 5):
            with self.subTest(option=option):
                before = copy.deepcopy(BASE)
                py = step_shop(before, 2, option)
                self.assertEqual(before, BASE)
                self.assertEqual(py["state"], BASE)
                self.assertFalse(py["success"])
                self.assertEqual(py["event"], "shop_unmatched_option")
                self.assertNotIn("sound", py)

                js = self.run_node(BASE, 2, option)
                self.assertTrue(js["accepted"])
                self.assertEqual(js["result"], py)


if __name__ == "__main__":
    unittest.main()

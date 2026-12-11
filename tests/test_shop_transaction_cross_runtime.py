"""Cross-runtime vectors for the source-text-confirmed shop transaction slice.

The expected values come from the pinned dual FFDec exports. Tests compare
Python and JavaScript deterministically; they do not execute Flash/AVM1.
"""
import json
import subprocess
import unittest
from copy import deepcopy

from core.shop_transactions import apply_shop_transaction


BASE = {
    "money": 250, "hp": 1000, "attack": 10, "defense": 12,
    "keys": {"yellow": 2, "blue": 1, "red": 0},
}


class ShopTransactionCrossRuntimeTests(unittest.TestCase):
    def test_python_vectors_match_javascript_and_source_observations(self):
        vectors = [
            {"frame": 3, "case_id": 1, "state": BASE,
             "expected": {"money": 150, "hp": 5000, "attack": 10, "defense": 12,
                          "keys": {"yellow": 2, "blue": 1, "red": 0}},
             "kind": "purchased", "sound": "music_11", "transition": "none"},
            {"frame": 3, "case_id": 2, "state": BASE,
             "expected": {"money": 150, "hp": 1000, "attack": 30, "defense": 12,
                          "keys": {"yellow": 2, "blue": 1, "red": 0}},
             "kind": "purchased", "sound": "music_11", "transition": "none"},
            {"frame": 3, "case_id": 3, "state": BASE,
             "expected": {"money": 150, "hp": 1000, "attack": 10, "defense": 32,
                          "keys": {"yellow": 2, "blue": 1, "red": 0}},
             "kind": "purchased", "sound": "music_11", "transition": "none"},
            {"frame": 3, "case_id": 1, "state": {**BASE, "money": 99},
             "expected": {**BASE, "money": 99},
             "kind": "insufficient_funds", "sound": "music_09", "transition": "none"},
            {"frame": 5, "case_id": 1, "state": BASE,
             "expected": {"money": 257, "hp": 1000, "attack": 10, "defense": 12,
                          "keys": {"yellow": 1, "blue": 1, "red": 0}},
             "kind": "exchanged", "sound": "music_11", "transition": "none"},
            {"frame": 5, "case_id": 2, "state": BASE,
             "expected": {"money": 285, "hp": 1000, "attack": 10, "defense": 12,
                          "keys": {"yellow": 2, "blue": 0, "red": 0}},
             "kind": "exchanged", "sound": "music_11", "transition": "none"},
            {"frame": 5, "case_id": 3, "state": BASE,
             "expected": {**BASE},
             "kind": "insufficient_key", "sound": "music_09", "transition": "none"},
            {"frame": 3, "case_id": 4, "state": {**BASE, "money": 0},
             "expected": {**BASE, "money": 0},
             "kind": "shop_closed", "sound": "music_07", "transition": "gotoAndPlay:end"},
            {"frame": 5, "case_id": 4, "state": BASE,
             "expected": BASE,
             "kind": "shop_closed", "sound": "music_07", "transition": "gotoAndStop:end"},
        ]
        payload = []
        python_results = []
        for vector in vectors:
            before = deepcopy(vector["state"])
            result = apply_shop_transaction(before, vector["frame"], vector["case_id"])
            self.assertEqual(result["state"], vector["expected"])
            self.assertEqual(result["event"]["kind"], vector["kind"])
            self.assertEqual(result["event"]["sound_id"], vector["sound"])
            self.assertEqual(result["transition"], vector["transition"])
            self.assertEqual(before, vector["state"], "input state must not be mutated")
            payload.append({k: vector[k] for k in ("state", "frame", "case_id")})
            python_results.append(result)

        script = """
import { applyShopTransaction } from './web/shop_transactions.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const vectors = JSON.parse(input);
process.stdout.write(JSON.stringify(vectors.map(v =>
  applyShopTransaction(v.state, v.frame, v.case_id))));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps(payload), text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(completed.stdout), python_results)

    def test_arithmetic_overflow_is_rejected_in_both_runtimes(self):
        limit = (1 << 53) - 1
        states = [
            {**BASE, "hp": limit},
            {**BASE, "money": limit, "keys": {"yellow": 1, "blue": 0, "red": 0}},
        ]
        operations = [(3, 1), (5, 1)]
        script = """
import { applyShopTransaction } from './web/shop_transactions.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {states, operations} = JSON.parse(input);
const results = states.map((state, i) => {
  const before = structuredClone(state);
  let rejected = false;
  try { applyShopTransaction(state, operations[i][0], operations[i][1]); }
  catch { rejected = true; }
  return {rejected, unchanged: JSON.stringify(state) === JSON.stringify(before)};
});
process.stdout.write(JSON.stringify(results));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps({"states": states, "operations": operations}),
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(completed.stdout), [
            {"rejected": True, "unchanged": True},
            {"rejected": True, "unchanged": True},
        ])
        for state, (frame, case_id) in zip(states, operations):
            before = deepcopy(state)
            with self.assertRaises(ValueError):
                apply_shop_transaction(state, frame, case_id)
            self.assertEqual(state, before)

    def test_invalid_frame_case_and_state_are_rejected(self):
        with self.assertRaises(ValueError):
            apply_shop_transaction(BASE, 2, 1)
        with self.assertRaises(ValueError):
            apply_shop_transaction(BASE, 3, 5)
        with self.assertRaises(ValueError):
            apply_shop_transaction({**BASE, "money": True}, 3, 1)


if __name__ == "__main__":
    unittest.main()

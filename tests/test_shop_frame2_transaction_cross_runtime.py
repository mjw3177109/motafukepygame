"""Frame-2 shop transaction vectors: source-transcribed values, dual-runtime parity.

These tests validate the deterministic Python/JS slice against recorded
FFDec source observations; they do not execute AVM1 or prove Flash parity.
"""
import json
import subprocess
import unittest
from copy import deepcopy

from core.shop_transactions import apply_shop_transaction


BASE = {
    "money": 50, "hp": 1000, "attack": 10, "defense": 12,
    "keys": {"yellow": 2, "blue": 1, "red": 0},
}


class ShopFrame2TransactionTests(unittest.TestCase):
    def test_three_frame2_purchases_match_expected_source_values(self):
        expected = [
            (1, {"money": 25, "hp": 1800, "attack": 10, "defense": 12}),
            (2, {"money": 25, "hp": 1000, "attack": 14, "defense": 12}),
            (3, {"money": 25, "hp": 1000, "attack": 10, "defense": 16}),
        ]
        for case_id, values in expected:
            with self.subTest(case_id=case_id):
                before = deepcopy(BASE)
                result = apply_shop_transaction(before, 2, case_id)
                for key, value in values.items():
                    self.assertEqual(result["state"][key], value)
                self.assertEqual(result["event"], {
                    "kind": "purchased", "sound_id": "music_11", "case_id": case_id
                })
                self.assertEqual(result["transition"], "none")
                self.assertEqual(before, BASE)

    def test_price_boundary_and_insufficient_funds_are_atomic(self):
        for money, kind, final_money in ((24, "insufficient_funds", 24),
                                         (25, "purchased", 0)):
            state = {**BASE, "money": money}
            result = apply_shop_transaction(state, 2, 2)
            self.assertEqual(result["event"]["kind"], kind)
            self.assertEqual(result["state"]["money"], final_money)
            self.assertEqual(state["money"], money)

    def test_close_event_and_unsupported_frame(self):
        result = apply_shop_transaction(BASE, 2, 4)
        self.assertEqual(result["event"]["sound_id"], "music_07")
        self.assertEqual(result["transition"], "gotoAndPlay:end")
        with self.assertRaisesRegex(ValueError, "only audited shop frames"):
            apply_shop_transaction(BASE, 4, 1)

    def test_python_and_javascript_frame2_vectors_match(self):
        vectors = [
            {"state": BASE, "frame": 2, "case_id": case_id}
            for case_id in (1, 2, 3, 4)
        ] + [
            {"state": {**BASE, "money": 24}, "frame": 2, "case_id": 1},
        ]
        expected = [apply_shop_transaction(v["state"], v["frame"], v["case_id"])
                    for v in vectors]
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
            input=json.dumps(vectors), text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(completed.stdout), expected)


if __name__ == "__main__":
    unittest.main()

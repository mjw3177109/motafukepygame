"""Regression for the GameRuntime-to-shop state bridge."""
import json
import subprocess
import unittest
from core.shop_runtime_adapter import apply_shop_to_runtime_state


class ShopRuntimeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "floor_id": "00", "grid": [[1] * 11 for _ in range(11)],
            "row": 9, "col": 5, "money": 100, "hp": 1000,
            "attack": 10, "defense": 10,
            "keys": {"yellow": 1, "blue": 0, "red": 0},
        }

    def test_python_bridge_preserves_world_fields_and_applies_purchase(self):
        result = apply_shop_to_runtime_state(self.state, 3, 1)
        self.assertEqual(result["state"]["money"], 0)
        self.assertEqual(result["state"]["hp"], 5000)
        self.assertEqual((result["state"]["row"], result["state"]["col"]), (9, 5))
        self.assertEqual(result["event"]["kind"], "purchased")
        self.assertEqual(self.state["money"], 100)

    def test_python_bridge_rejects_missing_runtime_fields(self):
        with self.assertRaises(ValueError):
            apply_shop_to_runtime_state({"floor_id": "00", "grid": [], "row": 0, "col": 0, "hp": 1000, "attack": 10, "defense": 10, "keys": {"yellow": 0, "blue": 0, "red": 0}}, 3, 1)

    def test_javascript_bridge_matches_python_result(self):
        payload = {"state": self.state, "frame": 5, "case_id": 1}
        script = """
          import { applyShopToRuntimeState } from './web/shop_runtime_adapter.mjs';
          let input = '';
          for await (const chunk of process.stdin) input += chunk;
          const p = JSON.parse(input);
          console.log(JSON.stringify(applyShopToRuntimeState(p.state, p.frame, p.case_id)));
        """
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps(payload), text=True, capture_output=True, check=True,
        )
        actual = json.loads(completed.stdout)
        expected = apply_shop_to_runtime_state(self.state, 5, 1)
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()

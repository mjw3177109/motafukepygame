import json
import unittest
from pathlib import Path
from core.input_gate import allows_normal_move

VECTORS = json.loads(
    (Path(__file__).parent / "fixtures" / "original_input_gate_vectors.json").read_text(encoding="utf-8")
)

class InputGateTests(unittest.TestCase):
    def test_shared_original_vectors(self):
        self.assertEqual(VECTORS["schema_version"], 1)
        self.assertEqual(VECTORS["source"]["handler"], "DefineButton2_856")
        for case in VECTORS["cases"]:
            with self.subTest(vector=case["id"]):
                self.assertIs(allows_normal_move(case["flags"]), case["allow"])

if __name__ == "__main__":
    unittest.main()

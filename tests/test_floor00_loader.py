import json
import unittest
from copy import deepcopy
from pathlib import Path
from core.floor00_loader import load_floor00, validate_floor_payload

PAYLOAD = json.loads((Path(__file__).parents[1] / "data/original_floors.json").read_text(encoding="utf-8"))

class Floor00LoaderTests(unittest.TestCase):
    def test_loads_all_27_source_pinned_floors_and_floor00_spawn(self):
        result = load_floor00()
        self.assertEqual(result["floor_id"], "00")
        self.assertEqual((result["spawn"]["row"], result["spawn"]["col"], result["spawn"]["tile"]), (9,5,99))
        self.assertEqual(len(result["grid"]), 11)
        self.assertTrue(all(len(row)==11 for row in result["grid"]))
        self.assertEqual(result["grid"][9][5], 99)
        self.assertEqual(sum(tile==99 for row in result["grid"] for tile in row), 1)

    def test_returns_copy_not_mutating_source_payload(self):
        payload=deepcopy(PAYLOAD)
        result=load_floor00()
        before=deepcopy(payload["floors"]["00"])
        result["grid"][0][0]=999
        self.assertEqual(payload["floors"]["00"], before)

    def test_rejects_wrong_provenance(self):
        payload=deepcopy(PAYLOAD); payload["source"]["swf_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"provenance"):
            validate_floor_payload(payload)

    def test_rejects_wrong_floor_dimensions(self):
        payload=deepcopy(PAYLOAD); payload["floors"]["00"][0].pop()
        with self.assertRaisesRegex(ValueError,"11x11"):
            validate_floor_payload(payload)

    def test_rejects_boolean_tile_values(self):
        payload=deepcopy(PAYLOAD); payload["floors"]["00"][0][0]=False
        with self.assertRaisesRegex(ValueError,"invalid tile"):
            validate_floor_payload(payload)

    def test_rejects_duplicate_or_missing_spawn_marker(self):
        payload=deepcopy(PAYLOAD); payload["floors"]["00"][0][0]=99
        with self.assertRaisesRegex(ValueError,"spawn marker"):
            validate_floor_payload(payload)

if __name__ == "__main__":
    unittest.main()

"""Pin the original Flash source evidence for the Tile 39 gold block."""
import json
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "data/original_gold_block_tile39_evidence_v1.json"


class OriginalGoldBlockEvidenceTests(unittest.TestCase):
    def test_source_identity_and_tile_effect_are_pinned(self):
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        source = data["source"]
        self.assertEqual(source["swf_sha256"], "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9")
        self.assertEqual(source["audit_run_id"], 48704135321)
        self.assertEqual(source["artifact_id"], 16481704037)
        self.assertEqual(source["export_sha256"], "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034")
        self.assertEqual((source["line_start"], source["line_end"]), (860, 870))
        self.assertEqual(data["tile_event"]["tile_id"], 39)
        self.assertEqual(data["tile_event"]["money_delta"], 300)
        self.assertEqual(data["tile_event"]["grid_after"], 0)
        self.assertIn("not_avm1_execution", source["status"])


if __name__ == "__main__":
    unittest.main()

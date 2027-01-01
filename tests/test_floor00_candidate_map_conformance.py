"""Verify Floor 00 candidate counts against the source-pinned original map."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_MAP_BLOB_SHA = "873afc06f9a5172229b2fd4b05bc352f2e5d2834"


class Floor00CandidateMapConformanceTests(unittest.TestCase):
    def test_candidate_cell_counts_match_source_pinned_floor00(self):
        map_path = ROOT / "data/original_floors.json"
        raw_map = map_path.read_bytes()
        git_blob = b"blob " + str(len(raw_map)).encode("ascii") + b"\0" + raw_map
        self.assertEqual(hashlib.sha1(git_blob).hexdigest(), EXPECTED_MAP_BLOB_SHA)

        source = json.loads(raw_map.decode("utf-8"))
        grid = source["floors"]["00"]
        self.assertEqual(len(grid), 11)
        self.assertTrue(all(len(row) == 11 for row in grid))

        actual_counts = {}
        for row in grid:
            for tile_id in row:
                actual_counts[tile_id] = actual_counts.get(tile_id, 0) + 1

        manifest = json.loads((ROOT / "data/floor00_asset_candidates.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["approval"]["runtime_binding_approved"])
        self.assertFalse(manifest["approval"]["visual_parity_verified"])
        self.assertFalse(manifest["approval"]["flash_runtime_verified"])

        candidate_ids = [candidate["tile_id"] for candidate in manifest["candidates"]]
        self.assertEqual(
            len(candidate_ids),
            len(set(candidate_ids)),
            "candidate manifest must not contain duplicate tile IDs",
        )
        self.assertEqual(
            set(candidate_ids),
            set(actual_counts),
            "candidate manifest must cover every and only tile ID present on Floor 00",
        )

        for candidate in manifest["candidates"]:
            tile_id = candidate["tile_id"]
            self.assertEqual(
                candidate["cell_count"],
                actual_counts.get(tile_id, 0),
                f"tile {tile_id} candidate count must match the original Floor 00 map",
            )


if __name__ == "__main__":
    unittest.main()

"""Verify Floor 00 candidate counts against the source-pinned original map."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_MAP_BLOB_SHA = "873afc06f9a5172229b2fd4b05bc352f2e5d2834"


class Floor00CandidateMapConformanceTests(unittest.TestCase):
    @staticmethod
    def _is_json_integer(value):
        """JSON integers must not accept Python bool, despite bool subclassing int."""
        return type(value) is int

    def test_json_integer_guard_rejects_booleans(self):
        self.assertTrue(self._is_json_integer(0))
        self.assertTrue(self._is_json_integer(24))
        self.assertFalse(self._is_json_integer(True))
        self.assertFalse(self._is_json_integer(False))

    def test_candidate_cell_counts_match_source_pinned_floor00(self):
        map_path = ROOT / "data/original_floors.json"
        raw_map = map_path.read_bytes()
        git_blob = b"blob " + str(len(raw_map)).encode("ascii") + b"\\0" + raw_map
        self.assertEqual(hashlib.sha1(git_blob).hexdigest(), EXPECTED_MAP_BLOB_SHA)

        source = json.loads(raw_map.decode("utf-8"))
        grid = source["floors"]["00"]
        self.assertEqual(len(grid), 11)
        self.assertTrue(all(len(row) == 11 for row in grid))
        self.assertTrue(
            all(self._is_json_integer(tile_id) for row in grid for tile_id in row),
            "source map tile IDs must be JSON integers, not booleans or other values",
        )

        actual_counts = {}
        for row in grid:
            for tile_id in row:
                actual_counts[tile_id] = actual_counts.get(tile_id, 0) + 1

        manifest = json.loads((ROOT / "data/floor00_asset_candidates.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["approval"]["runtime_binding_approved"])
        self.assertFalse(manifest["approval"]["visual_parity_verified"])
        self.assertFalse(manifest["approval"]["flash_runtime_verified"])

        candidate_ids = [candidate["tile_id"] for candidate in manifest["candidates"]]
        for candidate in manifest["candidates"]:
            self.assertIs(
                self._is_json_integer(candidate["tile_id"]),
                True,
                "candidate tile_id must be a JSON integer, not a boolean",
            )
            self.assertIs(
                self._is_json_integer(candidate["cell_count"]),
                True,
                "candidate cell_count must be a JSON integer, not a boolean",
            )
            self.assertGreaterEqual(candidate["cell_count"], 0)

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

    def test_manifest_provenance_matches_source_pinned_map(self):
        map_path = ROOT / "data/original_floors.json"
        raw_map = map_path.read_bytes()
        source = json.loads(raw_map.decode("utf-8"))
        manifest = json.loads((ROOT / "data/floor00_asset_candidates.json").read_text(encoding="utf-8"))
        evidence = manifest["evidence"]

        self.assertEqual(
            evidence["floor00_map_sha256"],
            hashlib.sha256(raw_map).hexdigest(),
            "manifest must pin the exact source map bytes",
        )
        self.assertEqual(
            evidence["swf_sha256"],
            source["source"]["swf_sha256"],
            "manifest and map must identify the same original SWF",
        )
        self.assertEqual(
            evidence["actionscript_sha256"],
            source["source"]["renderer_actionscript_sha256"],
            "manifest candidate evidence must match the map's renderer ActionScript",
        )


if __name__ == "__main__":
    unittest.main()

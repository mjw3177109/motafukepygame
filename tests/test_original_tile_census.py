"""Regression checks that the committed Tile census is derived from all 27 raw maps.

This validates counts and provenance only; it deliberately assigns no gameplay
meaning to any Tile ID.
"""
import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "original_floors.json"
CENSUS_PATH = ROOT / "data" / "original_tile_census_v1.json"
EXPECTED_MAP_BLOB_SHA = "3ee4dccadc5060e0f5317774bb66b9ce982399e2"
EXPECTED_SOURCE = {
    "swf_sha256": "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
    "actionscript_sha256": "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c",
    "renderer_actionscript_sha256": "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034",
}


def git_blob_sha(data):
    """Return Git's SHA-1 for a file blob, including its canonical header."""
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def derive_census(floors):
    per_floor = {}
    global_counts = Counter()
    for floor, matrix in floors.items():
        if len(matrix) != 11 or any(len(row) != 11 for row in matrix):
            raise ValueError(f"invalid 11x11 matrix: {floor}")
        counts = Counter()
        for row in matrix:
            for tile in row:
                if type(tile) is not int:
                    raise ValueError(f"non-integer tile in floor {floor}")
                counts[str(tile)] += 1
                global_counts[str(tile)] += 1
        per_floor[floor] = {
            "rows": 11, "columns": 11, "cells": 121,
            "tile_counts": dict(sorted(counts.items(), key=lambda item: int(item[0]))),
        }
    return per_floor, dict(sorted(global_counts.items(), key=lambda item: int(item[0])))


class OriginalTileCensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map_bytes = MAP_PATH.read_bytes()
        cls.maps = json.loads(cls.map_bytes.decode("utf-8"))
        cls.census = json.loads(CENSUS_PATH.read_text(encoding="utf-8"))

    def test_census_matches_every_cell_of_all_27_source_maps(self):
        floors = self.maps["floors"]
        self.assertEqual(set(floors), {f"{i:02d}" for i in range(27)})
        per_floor, global_counts = derive_census(floors)
        self.assertEqual(self.census["floor_count"], 27)
        self.assertEqual(self.census["total_cells"], 3267)
        self.assertEqual(self.census["floors"], per_floor)
        self.assertEqual(self.census["global_tile_counts"], global_counts)
        self.assertEqual(sum(global_counts.values()), 3267)

    def test_census_provenance_is_pinned_to_the_map_source(self):
        map_source = self.maps["source"]
        census_source = self.census["source"]
        for key, expected in EXPECTED_SOURCE.items():
            self.assertEqual(map_source[key], expected)
        self.assertEqual(census_source["swf_sha256"], map_source["swf_sha256"])
        self.assertEqual(census_source["actionscript_sha256"], map_source["actionscript_sha256"])
        self.assertEqual(census_source["renderer_actionscript_sha256"],
                         map_source["renderer_actionscript_sha256"])
        self.assertEqual(census_source["index_order"], "[row][column] (untransposed)")
        self.assertEqual(self.census["kind"],
                         "source-derived tile census; semantic classification intentionally omitted")

    def test_map_blob_sha_is_computed_from_exact_committed_bytes(self):
        actual_blob_sha = git_blob_sha(self.map_bytes)
        self.assertEqual(actual_blob_sha, EXPECTED_MAP_BLOB_SHA)
        self.assertEqual(self.census["source"]["map_blob_sha"], actual_blob_sha)

    def test_count_derivation_rejects_boolean_tiles(self):
        bad = {"00": [[0] * 11 for _ in range(11)]}
        bad["00"][0][0] = True
        with self.assertRaisesRegex(ValueError, "non-integer"):
            derive_census(bad)

    def test_count_derivation_rejects_wrong_dimensions(self):
        with self.assertRaisesRegex(ValueError, "11x11"):
            derive_census({"00": [[0] * 10 for _ in range(11)]})


if __name__ == "__main__":
    unittest.main()

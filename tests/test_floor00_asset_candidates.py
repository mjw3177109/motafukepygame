import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class Floor00AssetCandidateManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/floor00_asset_candidates.json").read_text(encoding="utf-8"))

    def test_manifest_is_explicitly_unapproved(self):
        self.assertEqual(self.data["schema_version"], 1)
        self.assertFalse(self.data["approval"]["runtime_binding_approved"])
        self.assertFalse(self.data["approval"]["visual_parity_verified"])
        self.assertFalse(self.data["approval"]["flash_runtime_verified"])

    def test_source_artifact_provenance_is_pinned(self):
        evidence = self.data["evidence"]
        self.assertEqual(evidence["workflow_run_id"], 51264360310)
        self.assertEqual(evidence["artifact_id"], 17634259422)
        for key in ("artifact_sha256", "swf_sha256", "ffdec_sha256", "sprite_inventory_sha256", "floor00_map_sha256", "display_rules_sha256", "actionscript_sha256"):
            self.assertRegex(evidence[key], r"^[0-9a-f]{64}$")

    def test_candidate_tile_ids_are_unique(self):
        ids = [item["tile_id"] for item in self.data["candidates"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_sprite_candidate_frame_counts_are_positive(self):
        for item in self.data["candidates"]:
            if item["sprite_directory"] is not None:
                self.assertGreater(item["artifact_png_count"], 0)
                self.assertTrue(item["sprite_directory"].startswith("resources/sprites/DefineSprite_"))

    def test_candidate_sprite_path_matches_character_id_and_alias(self):
        for item in self.data["candidates"]:
            path = item["sprite_directory"]
            if path is None:
                continue
            match = re.fullmatch(r"resources/sprites/DefineSprite_(\d+)_([A-Za-z0-9_]+)", path)
            self.assertIsNotNone(match, item)
            self.assertEqual(int(match.group(1)), item["character_id"], item)
            expected_alias = f"mt_{item['tile_id']:02d}"
            self.assertEqual(item.get("alias"), expected_alias, item)
            self.assertEqual(match.group(2), expected_alias, item)

    def test_candidate_cell_and_frame_counts_are_positive_integers(self):
        for item in self.data["candidates"]:
            if item["sprite_directory"] is None:
                continue
            self.assertIs(type(item["cell_count"]), int, item)
            self.assertGreater(item["cell_count"], 0, item)
            self.assertIs(type(item["artifact_png_count"]), int, item)
            self.assertGreater(item["artifact_png_count"], 0, item)

    def test_unmapped_marker_candidates_remain_unbound(self):
        by_tile = {item["tile_id"]: item for item in self.data["candidates"]}
        for tile_id in (0, 98):
            self.assertIsNone(by_tile[tile_id]["character_id"])
            self.assertIsNone(by_tile[tile_id]["sprite_directory"])

    def test_all_candidates_remain_unapproved(self):
        for item in self.data["candidates"]:
            self.assertFalse(item.get("runtime_binding_approved", False))
            self.assertFalse(item.get("visual_parity_verified", False))


    def test_candidate_cell_counts_match_source_floor00_map_snapshot(self):
        from collections import Counter

        fixture_path = ROOT / "tests/fixtures/floor00_map_source_snapshot.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertEqual(
            fixture["source_file_git_blob_sha"],
            "873afc06f9a5172229b2fd4b05bc352f2e5d2834",
        )
        floor = fixture["map"]
        self.assertEqual(len(floor), 11)
        self.assertTrue(all(len(row) == 11 for row in floor))
        self.assertTrue(
            all(type(tile) is int and tile >= 0 for row in floor for tile in row),
            "Floor 00 map cells must be non-negative integer tile IDs",
        )
        actual_counts = Counter(tile for row in floor for tile in row)
        candidate_ids = {item["tile_id"] for item in self.data["candidates"]}
        self.assertEqual(
            set(actual_counts),
            candidate_ids,
            "candidate manifest must cover every distinct Tile ID in the pinned Floor 00 map",
        )
        for item in self.data["candidates"]:
            # bool is a subclass of int in Python; reject it explicitly for
            # manifest counts, including candidates without a Sprite binding.
            self.assertIs(type(item["cell_count"]), int, item)
            self.assertGreater(item["cell_count"], 0, item)
            self.assertEqual(
                item["cell_count"],
                actual_counts[item["tile_id"]],
                f"Tile {item['tile_id']} count differs from pinned Floor 00 map",
            )
        self.assertEqual(sum(actual_counts.values()), 121)

if __name__ == "__main__":
    unittest.main()

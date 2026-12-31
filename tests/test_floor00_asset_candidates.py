import json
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

    def test_unmapped_marker_candidates_remain_unbound(self):
        by_tile = {item["tile_id"]: item for item in self.data["candidates"]}
        for tile_id in (0, 98):
            self.assertIsNone(by_tile[tile_id]["character_id"])
            self.assertIsNone(by_tile[tile_id]["sprite_directory"])

    def test_all_candidates_remain_unapproved(self):
        for item in self.data["candidates"]:
            self.assertFalse(item.get("runtime_binding_approved", False))
            self.assertFalse(item.get("visual_parity_verified", False))

if __name__ == "__main__":
    unittest.main()

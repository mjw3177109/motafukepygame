import json
import tempfile
import unittest
from pathlib import Path

from scripts.ffdec.build_floor00_asset_candidates import build_candidates, read_export_assets


class Floor00AssetCandidateTests(unittest.TestCase):
    def test_exportassets_alias_is_pinned_to_character_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "swf-tags.txt"
            raw = b"\x01\x00\xdc\x00mt_01\x00"
            path.write_text(f"00000000: 1. ExportAssets tagId= 56 len= {len(raw)} " + raw.hex(" ") + "\n")
            self.assertEqual(read_export_assets(path), {"mt_01": 220})

    def test_ambiguous_alias_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "swf-tags.txt"
            rows = []
            for index, character_id in enumerate((220, 221)):
                raw = b"\x01\x00" + character_id.to_bytes(2, "little") + b"mt_01\x00"
                rows.append(f"{index:08x}: {index + 1}. ExportAssets tagId= 56 len= {len(raw)} " + raw.hex(" "))
            path.write_text("\n".join(rows))
            with self.assertRaisesRegex(ValueError, "ambiguous ExportAssets"):
                read_export_assets(path)

    def test_tile98_is_directional_control_not_missing_sprite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            grid = [[0] * 11 for _ in range(11)]
            grid[1][5] = 98
            (root / "floor00-map.json").write_text(json.dumps({"grid": grid}))
            (root / "floor00-display-rules.json").write_text(json.dumps({
                "source": {"path": "DoAction_2.as", "sha256": "pinned"},
                "display_rules": {
                    "tile_alias_rules": ["otherwise -> mt_<tile_id>"],
                    "screen_x": "207 + column * 32",
                    "screen_y": "47 + row * 32",
                    "depth": "500 + (row + 1) * 11 + column + 1",
                    "hero_selection": {"marker_to_hero": [{"arrow_id": 2, "tile_id": 98}]}
                }
            }))
            (root / "swf-tags.txt").write_text("")
            (root / "sprite-inventory.json").write_text(json.dumps({
                "source": {"swf_sha256": "swf", "ffdec_sha256": "ffdec"},
                "sprites": []
            }))
            result = build_candidates(root)
            candidate = next(item for item in result["candidates"] if item["tile_id"] == 98)
            self.assertEqual(candidate["status"], "directional_hero_marker_control_only")
            self.assertIsNone(candidate["alias"])
            self.assertFalse(result["approval"]["runtime_binding_approved"])


if __name__ == "__main__":
    unittest.main()

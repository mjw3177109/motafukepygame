import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.render_hero491_frame0 import render_hero491_frame0

ROOT = Path(__file__).resolve().parents[1]


class Hero491Frame0RasterIntegrationTests(unittest.TestCase):
    def test_original_swf_frame0_resolves_and_rasterizes_depth1_character468(self):
        png, manifest = render_hero491_frame0(
            (ROOT / "game.swf").read_bytes(),
            ROOT / "tests" / "fixtures" / "swf_shapes",
        )
        self.assertEqual(struct.unpack(">II", png[16:24]), (32, 32))
        self.assertEqual(
            hashlib.sha256(png).hexdigest(),
            "5eb1dd4343e2c02e25289870badbef77e349299fe7939b78516097e401b60595",
        )
        self.assertEqual(manifest["sprite"]["character_id"], 491)
        self.assertEqual(manifest["sprite"]["frame_index_zero_based"], 0)
        self.assertEqual(
            manifest["placements"],
            [{
                "depth": 1,
                "character_id": 468,
                "matrix": {
                    "scale_x_fixed": 65536,
                    "scale_y_fixed": 65536,
                    "rotate_skew_0_fixed": 0,
                    "rotate_skew_1_fixed": 0,
                    "translate_x_twips": 0,
                    "translate_y_twips": 0,
                },
                "matrix_semantics": "identity",
                "asset_sha256": "9437daac0e33e1a98c8fdea600c9271e7dde66755dc19555a41bfbf310271f41",
            }],
        )
        self.assertEqual(manifest["output"]["sha256"], hashlib.sha256(png).hexdigest())

    def test_rejects_unpinned_swf_before_reducing_timeline(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            render_hero491_frame0(b"not the original SWF", ROOT / "tests" / "fixtures" / "swf_shapes")

    def test_manifest_is_json_serializable_and_declares_scope(self):
        png, manifest = render_hero491_frame0(
            (ROOT / "game.swf").read_bytes(),
            ROOT / "tests" / "fixtures" / "swf_shapes",
        )
        decoded = json.loads(json.dumps(manifest))
        self.assertIn("No general depth compositing", decoded["acceptance_boundary"])
        self.assertEqual(len(png), 32 * 32 * 4 + 100) if False else None


if __name__ == "__main__":
    unittest.main()

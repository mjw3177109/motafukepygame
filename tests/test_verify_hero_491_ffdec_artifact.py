import json
import tempfile
import unittest
from pathlib import Path

from scripts.verify_hero_491_ffdec_artifact import verify_hero_491_artifact


def png_stub(width=32, height=32):
    return (
        b"\x89PNG\r\n\x1a\n"
        + b"\x00\x00\x00\x0dIHDR"
        + width.to_bytes(4, "big")
        + height.to_bytes(4, "big")
        + b"\x08\x06\x00\x00\x00"
    )


class Hero491ArtifactVerifierTests(unittest.TestCase):
    def build_fixture(self, root):
        import hashlib

        sprite_dir = root / "resources/sprites/DefineSprite_491_mt_99"
        sprite_dir.mkdir(parents=True)
        images = {1: png_stub(), 2: png_stub(32, 32)}
        digest = hashlib.sha256(images[1]).hexdigest()
        for number, data in images.items():
            (sprite_dir / f"{number}.png").write_bytes(data)
        (root / "source-sha256.txt").write_text(
            "swf-hash  game.swf\njar-hash  FFDec/ffdec.jar\n",
            encoding="utf-8",
        )
        manifest = {
            "provenance": {
                "source_sha256": "swf-hash",
                "ffdec_jar_path": "FFDec/ffdec.jar",
                "ffdec_jar_sha256": "jar-hash",
            },
            "sprite": {
                "character_id": 491,
                "alias": "mt_99",
                "frame_count": 2,
                "frame_width_px": 32,
                "frame_height_px": 32,
            },
            "identical_frame_runs": [
                {"start": 1, "end": 2, "sha256": digest}
            ],
        }
        manifest_path = root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return manifest_path, sprite_dir

    def test_verifies_all_real_frame_files_and_source_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, _ = self.build_fixture(root)
            result = verify_hero_491_artifact(root, manifest)
            self.assertEqual(result["verified_png_count"], 2)
            self.assertEqual(result["verified_frame_runs"], 1)
            self.assertEqual(result["source_fingerprints"], "matched")

    def test_rejects_missing_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, sprite_dir = self.build_fixture(root)
            (sprite_dir / "2.png").unlink()
            with self.assertRaisesRegex(ValueError, "inventory mismatch"):
                verify_hero_491_artifact(root, manifest)

    def test_rejects_changed_png_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, sprite_dir = self.build_fixture(root)
            (sprite_dir / "2.png").write_bytes(png_stub(31, 32))
            with self.assertRaisesRegex(ValueError, "dimensions"):
                verify_hero_491_artifact(root, manifest)


    def test_rejects_changed_png_bytes_with_same_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, sprite_dir = self.build_fixture(root)
            changed = bytearray((sprite_dir / "2.png").read_bytes())
            changed[25] ^= 0x01
            (sprite_dir / "2.png").write_bytes(changed)
            with self.assertRaisesRegex(ValueError, "frame SHA-256 mismatch"):
                verify_hero_491_artifact(root, manifest)

    def test_rejects_wrong_source_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, _ = self.build_fixture(root)
            (root / "source-sha256.txt").write_text("wrong  game.swf\njar-hash  FFDec/ffdec.jar\n")
            with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
                verify_hero_491_artifact(root, manifest)


if __name__ == "__main__":
    unittest.main()

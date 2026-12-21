import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.ffdec.build_sprite_inventory import build_inventory


def png_stub(width=2, height=3):
    return b"\\x89PNG\\r\\n\\x1a\\n" + b"\\x00\\x00\\x00\\x0dIHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\\x08\\x06\\x00\\x00\\x00"


class SpriteInventoryTests(unittest.TestCase):
    def test_inventory_pins_sprite_frames_without_approving_runtime_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "artifact.zip"
            first = png_stub()
            second = png_stub(4, 5)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("source-sha256.txt", "abc  game.swf\\ndef  FFDec/ffdec.jar\\n")
                archive.writestr("resources/sprites/DefineSprite_223_mt_00/1.png", first)
                archive.writestr("resources/sprites/DefineSprite_223_mt_00/2.png", second)
                archive.writestr("resources/sprites/DefineSprite_999_mt_say_01/1.png", first)
                archive.writestr("resources/sprites/DefineSprite_998_now_time_list/1.png", first)
            result = build_inventory(str(path))
            self.assertEqual(result["sprite_directory_count"], 2)
            self.assertNotIn("now_time_list", {item["alias"] for item in result["sprites"]})
            self.assertEqual(result["numeric_mt_alias_count"], 1)
            self.assertEqual(result["non_numeric_mt_alias_count"], 1)
            sprite = result["sprites"][0]
            self.assertEqual(sprite["alias"], "mt_00")
            self.assertEqual(sprite["frame_numbers"], [1, 2])
            self.assertEqual(sprite["frames"][1]["width"], 4)
            self.assertEqual(sprite["frames"][0]["sha256"], hashlib.sha256(first).hexdigest())
            self.assertEqual(sprite["unique_frame_image_count"], 2)
            self.assertEqual(
                {tuple(group["frames"]) for group in sprite["frame_image_groups"]},
                {(1,), (2,)},
            )
            self.assertFalse(sprite["runtime_binding_approved"])
            self.assertFalse(sprite["visual_parity_verified"])

    def test_identical_png_frames_are_grouped_without_dropping_timeline_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "artifact.zip"
            repeated = png_stub()
            changed = png_stub(4, 5)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("source-sha256.txt", "")
                archive.writestr("resources/sprites/DefineSprite_155_mt_19/1.png", repeated)
                archive.writestr("resources/sprites/DefineSprite_155_mt_19/2.png", repeated)
                archive.writestr("resources/sprites/DefineSprite_155_mt_19/3.png", changed)
                archive.writestr("resources/sprites/DefineSprite_155_mt_19/4.png", repeated)
            sprite = build_inventory(str(path))["sprites"][0]
            self.assertEqual(sprite["frame_count"], 4)
            self.assertEqual(sprite["frame_numbers"], [1, 2, 3, 4])
            self.assertEqual(sprite["unique_frame_image_count"], 2)
            repeated_group = next(group for group in sprite["frame_image_groups"] if group["frames"] == [1, 2, 4])
            self.assertEqual(repeated_group["sha256"], hashlib.sha256(repeated).hexdigest())

    def test_directory_input_is_supported_for_ci_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "staged"
            root.mkdir()
            (root / "source-sha256.txt").write_text("abc  game.swf\\ndef  FFDec/ffdec.jar\\n", encoding="utf-8")
            sprite = root / "resources/sprites/DefineSprite_223_mt_00"
            sprite.mkdir(parents=True)
            (sprite / "1.png").write_bytes(png_stub())
            result = build_inventory(str(root))
            self.assertEqual(result["sprite_directory_count"], 1)
            self.assertEqual(result["source"]["swf_sha256"], "abc")

    def test_invalid_png_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "artifact.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("source-sha256.txt", "")
                archive.writestr("resources/sprites/DefineSprite_1_mt_00/1.png", b"not png")
            with self.assertRaisesRegex(ValueError, "not a valid PNG"):
                build_inventory(str(path))


if __name__ == "__main__":
    unittest.main()

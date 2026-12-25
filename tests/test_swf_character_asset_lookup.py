import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.swf_character_asset_lookup import load_character_svg
from scripts.swf_svg_asset_renderer import render_svg_png


FIXTURE = Path(__file__).parent / "fixtures" / "swf_shapes" / "character_468.svg"
PINNED_SHA256 = "9437daac0e33e1a98c8fdea600c9271e7dde66755dc19555a41bfbf310271f41"


class SwfCharacterAssetLookupTests(unittest.TestCase):
    def test_character_id_resolves_pinned_original_export_and_rasterizes(self):
        source = FIXTURE.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), PINNED_SHA256)
        with tempfile.TemporaryDirectory() as temp:
            asset = Path(temp) / "468.svg"
            asset.write_bytes(source)
            loaded = load_character_svg(temp, 468, expected_sha256=PINNED_SHA256)
        self.assertEqual(loaded, source)
        png = render_svg_png(loaded, 32, 32)
        self.assertEqual(png[:8], b"\\x89PNG\\r\\n\\x1a\\n")

    def test_rejects_invalid_ids_and_unpinned_content(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "468.svg").write_bytes(FIXTURE.read_bytes())
            for character_id in (0, 65536, True, "468"):
                with self.subTest(character_id=character_id):
                    with self.assertRaises(ValueError):
                        load_character_svg(temp, character_id)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                load_character_svg(temp, 468, expected_sha256="0" * 64)

    def test_missing_asset_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                load_character_svg(temp, 468)


if __name__ == "__main__":
    unittest.main()

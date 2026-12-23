import json
import tempfile
import unittest
from pathlib import Path

from scripts.ffdec.normalize_artifact_paths import normalize_tree


class NormalizeArtifactPathsTests(unittest.TestCase):
    def test_case_only_collisions_are_preserved_with_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "Upper.as").write_text("UPPER", encoding="utf-8")
            (source / "upper.as").write_text("lower", encoding="utf-8")
            (source / "ordinary.txt").write_text("same", encoding="utf-8")
            destination = root / "stage"

            mapping = normalize_tree(source, destination)

            self.assertEqual(len(mapping), 3)
            self.assertEqual(len({value.casefold() for value in mapping.values()}), 3)
            self.assertNotEqual(mapping["Upper.as"], "Upper.as")
            self.assertNotEqual(mapping["upper.as"], "upper.as")
            for original, stored in mapping.items():
                self.assertEqual(
                    (destination / stored).read_text(encoding="utf-8"),
                    (source / original).read_text(encoding="utf-8"),
                )
            manifest = json.loads((destination / "artifact-path-map.json").read_text())
            self.assertEqual(manifest["files"], mapping)

    def test_non_colliding_paths_keep_their_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "one.as").write_text("1", encoding="utf-8")
            (source / "two.as").write_text("2", encoding="utf-8")
            mapping = normalize_tree(source, root / "stage")
            self.assertEqual(mapping, {"one.as": "one.as", "two.as": "two.as"})


if __name__ == "__main__":
    unittest.main()

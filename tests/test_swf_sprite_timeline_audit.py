import unittest
from pathlib import Path

from scripts.export_swf_sprite_timeline_audit import build_sprite_timeline_audit


class Hero491TimelineAuditTests(unittest.TestCase):
    def test_exports_source_provenance_and_all_74_structural_snapshots(self):
        source = Path(__file__).resolve().parents[1] / "game.swf"
        report = build_sprite_timeline_audit(source.read_bytes(), 491)

        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["sprite"]["character_id"], 491)
        self.assertEqual(report["sprite"]["declared_frame_count"], 74)
        self.assertEqual(report["sprite"]["observed_showframe_count"], 74)
        self.assertEqual(report["sprite"]["snapshot_count"], 74)
        self.assertEqual(len(report["frames"]), 74)
        self.assertEqual(
            [frame["frame_index"] for frame in report["frames"]],
            list(range(74)),
        )
        self.assertEqual(
            [record["frame_index"] for record in report["tag_inventory"]["records"]
             if record["code"] == 1],
            list(range(74)),
        )
        self.assertTrue(report["source"]["sha256"])
        self.assertGreater(report["source"]["uncompressed_length"], 0)
        self.assertEqual(report["tag_inventory"]["counts_by_code"]["26"], 12)
        self.assertEqual(report["tag_inventory"]["counts_by_code"]["12"], 4)
        self.assertEqual(report["tag_inventory"]["counts_by_code"]["43"], 4)
        self.assertTrue(all(
            len(record["payload_hex"]) == record["payload_length"] * 2
            for record in report["tag_inventory"]["records"]
        ))
        self.assertTrue(all(
            report["tag_inventory"]["records"][i]["tag_offset_uncompressed"]
            < report["tag_inventory"]["records"][i + 1]["tag_offset_uncompressed"]
            for i in range(len(report["tag_inventory"]["records"]) - 1)
        ))
        self.assertTrue(all(
            obj["depth"] > 0
            for frame in report["frames"]
            for obj in frame["objects"]
        ))

    def test_unknown_character_id_fails_instead_of_emitting_empty_report(self):
        source = Path(__file__).resolve().parents[1] / "game.swf"
        with self.assertRaisesRegex(ValueError, "found 0"):
            build_sprite_timeline_audit(source.read_bytes(), 65535)


if __name__ == "__main__":
    unittest.main()

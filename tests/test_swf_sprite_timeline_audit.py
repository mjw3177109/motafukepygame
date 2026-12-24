import json
import unittest
from pathlib import Path

from scripts.export_swf_sprite_timeline_audit import (
    _decode_avm1_action_records,
    build_sprite_timeline_audit,
)


class Avm1ActionRecordTests(unittest.TestCase):
    def test_decodes_goto_frame_ui16_and_action_end(self):
        records = _decode_avm1_action_records(bytes.fromhex("810200110000"))
        self.assertEqual(records[0]["opcode"], 0x81)
        self.assertEqual(records[0]["name"], "ActionGotoFrame")
        self.assertEqual(records[0]["target_frame_index_zero_based"], 17)
        self.assertEqual(records[1]["name"], "ActionEnd")

    def test_rejects_truncated_long_action_header(self):
        with self.assertRaisesRegex(ValueError, "length"):
            _decode_avm1_action_records(bytes.fromhex("8102"))

    def test_rejects_truncated_long_action_payload(self):
        with self.assertRaisesRegex(ValueError, "boundary"):
            _decode_avm1_action_records(bytes.fromhex("81020011"))

    def test_rejects_goto_frame_with_wrong_operand_length(self):
        with self.assertRaisesRegex(ValueError, "exactly UI16"):
            _decode_avm1_action_records(bytes.fromhex("8101000000"))

    def test_requires_action_end_and_rejects_trailing_bytes(self):
        with self.assertRaisesRegex(ValueError, "ActionEnd"):
            _decode_avm1_action_records(bytes.fromhex("8102001100"))
        with self.assertRaisesRegex(ValueError, "follow"):
            _decode_avm1_action_records(bytes.fromhex("0000"))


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

    def test_ffdec_reference_covers_all_frames_and_pins_action_keyframes(self):
        root = Path(__file__).resolve().parents[1]
        reference = json.loads(
            (root / "tests/fixtures/hero_491_ffdec_reference.json").read_text(encoding="utf-8")
        )
        report = build_sprite_timeline_audit((root / "game.swf").read_bytes(), 491)

        self.assertEqual(reference["provenance"]["source_sha256"], report["source"]["sha256"])
        self.assertEqual(reference["sprite"]["frame_count"], 74)
        self.assertEqual(reference["provenance"]["artifact_entry_count"], 13975)
        self.assertEqual(reference["provenance"]["verified_hero_sprite_png_count"], 74)
        self.assertEqual(reference["provenance"]["verified_identical_frame_run_hashes"], 12)
        self.assertEqual(len(reference["provenance"]["artifact_zip_sha256"]), 64)
        self.assertEqual(len(reference["identical_frame_runs"]), 12)
        self.assertTrue(all(len(run["sha256"]) == 64 for run in reference["identical_frame_runs"]))
        expanded = [
            frame
            for run in reference["identical_frame_runs"]
            for frame in range(run["start"], run["end"] + 1)
        ]
        self.assertEqual(expanded, list(range(1, 75)))
        self.assertEqual(len(reference["identical_frame_runs"]), 12)
        observed_symbol_runs = []
        for frame in report["frames"]:
            self.assertEqual(len(frame["objects"]), 1)
            symbol = frame["objects"][0]["character_id"]
            frame_number = frame["frame_index"] + 1
            if not observed_symbol_runs or observed_symbol_runs[-1]["character_id"] != symbol:
                observed_symbol_runs.append({
                    "start": frame_number, "end": frame_number, "character_id": symbol
                })
            else:
                observed_symbol_runs[-1]["end"] = frame_number
        self.assertEqual(observed_symbol_runs, reference["display_list_child_character_runs"])

        # The source Hero container places exactly one child symbol at Depth 1.
        # Pin its identity transform so both renderers can use the same origin.
        for frame in report["frames"]:
            obj = frame["objects"][0]
            self.assertEqual(obj["depth"], 1)
            self.assertEqual(
                obj["matrix"],
                {
                    "scale_x_fixed": 65536,
                    "scale_y_fixed": 65536,
                    "rotate_skew_0_fixed": 0,
                    "rotate_skew_1_fixed": 0,
                    "translate_x_twips": 0,
                    "translate_y_twips": 0,
                    "bytes_consumed": 1,
                },
                msg=f"Hero 491 frame {frame['frame_index'] + 1} must retain identity placement",
            )
        self.assertEqual(
            [(x["start"], x["end"]) for x in observed_symbol_runs],
            [(x["start"], x["end"]) for x in reference["identical_frame_runs"]],
        )

        action_frames = [item["source_frame"] - 1 for item in reference["frame_actions"]]
        observed_action_frames = [
            item["frame_index"]
            for item in report["tag_inventory"]["records"]
            if item["code"] == 12
        ]
        self.assertEqual(observed_action_frames, action_frames)
        self.assertEqual(
            [item["label"] for item in report["frame_labels"]],
            ["one", "three", "five", "sever"],
        )
        self.assertEqual(
            [item["source_frame_index"] for item in report["frame_labels"]],
            [0, 17, 36, 55],
        )
        self.assertEqual(
            [item["source_frame_index"] for item in report["do_action_records"]],
            action_frames,
        )
        self.assertEqual(
            [
                record["target_frame_index_zero_based"]
                for action in report["do_action_records"]
                for record in action["records"]
                if record["opcode"] == 0x81
            ],
            [item["target_frame_one_based"] - 1 for item in reference["frame_actions"]],
        )
        self.assertTrue(all(
            item["semantic_decode"] == "bounded_avm1_action_record_decode"
            and item["payload_length"] > 0
            and len(item["payload_hex"]) == item["payload_length"] * 2
            for item in report["do_action_records"]
        ))
        self.assertEqual(
            [item["action"] for item in reference["frame_actions"]],
            ["gotoAndStop(1);", "gotoAndStop(18);", "gotoAndStop(37);", "gotoAndStop(56);"],
        )

    def test_unknown_character_id_fails_instead_of_emitting_empty_report(self):
        source = Path(__file__).resolve().parents[1] / "game.swf"
        with self.assertRaisesRegex(ValueError, "found 0"):
            build_sprite_timeline_audit(source.read_bytes(), 65535)


if __name__ == "__main__":
    unittest.main()

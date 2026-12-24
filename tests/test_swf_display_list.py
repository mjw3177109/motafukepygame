import struct
import unittest

from scripts.swf_display_list import DisplayList, DisplayListError, decode_place_object2_full


def tag(code, payload=b""):
    return {"code": code, "payload_hex": payload.hex()}


def place(depth, character_id, *, move=False, name=None):
    flags = (0x01 if move else 0) | 0x02
    payload = bytes([flags]) + struct.pack("<HH", depth, character_id)
    if name is not None:
        flags |= 0x20
        payload = bytes([flags]) + struct.pack("<HH", depth, character_id) + name.encode() + b"\x00"
    return tag(26, payload)


class DisplayListTests(unittest.TestCase):
    def test_place_showframe_move_and_snapshot_are_independent(self):
        dl = DisplayList()
        dl.apply_tags([
            place(3, 491),
            tag(1),
            place(3, 491, move=True, name="hero"),
            tag(1),
        ])
        self.assertEqual(dl.snapshots[0][3], {"character_id": 491})
        self.assertEqual(dl.snapshots[1][3], {"character_id": 491, "name": "hero"})
        self.assertNotIn("name", dl.snapshots[0][3])

    def test_non_move_place_replaces_occupied_depth_with_fresh_defaults(self):
        dl = DisplayList()
        dl.apply_tag(place(3, 491, name="old"))
        dl.apply_tag(place(3, 777))
        self.assertEqual(dl.objects[3], {"character_id": 777})

    def test_remove_object_requires_matching_character_and_depth(self):
        dl = DisplayList()
        dl.apply_tag(place(2, 491))
        with self.assertRaises(DisplayListError):
            dl.apply_tag(tag(5, struct.pack("<HH", 492, 2)))
        self.assertEqual(dl.objects[2]["character_id"], 491)
        dl.apply_tag(tag(5, struct.pack("<HH", 491, 2)))
        self.assertNotIn(2, dl.objects)

    def test_remove_object2_removes_by_depth(self):
        dl = DisplayList()
        dl.apply_tag(place(4, 777))
        dl.apply_tag(tag(28, struct.pack("<H", 4)))
        self.assertEqual(dl.objects, {})

    def test_move_cannot_create_an_object_at_empty_depth(self):
        dl = DisplayList()
        with self.assertRaises(DisplayListError):
            dl.apply_tag(tag(26, b"\x01" + struct.pack("<H", 9)))

    def test_rejects_legacy_and_place_object3_without_mutating_state(self):
        dl = DisplayList()
        dl.apply_tag(place(2, 491))
        before = {depth: dict(item) for depth, item in dl.objects.items()}
        for code in (4, 70):
            with self.subTest(code=code):
                with self.assertRaises(DisplayListError):
                    dl.apply_tag(tag(code, b"\\x00"))
                self.assertEqual(dl.objects, before)

    def test_rejects_clip_actions_instead_of_guessing(self):
        payload = b"\x82" + struct.pack("<HH", 1, 491) + b"\x00"
        with self.assertRaises(DisplayListError):
            decode_place_object2_full(payload)

    def test_rejects_zero_depth_and_unexpected_tail(self):
        with self.assertRaises(DisplayListError):
            decode_place_object2_full(b"\x02\x00\x00\x01\x00")
        with self.assertRaises(DisplayListError):
            decode_place_object2_full(b"\x02\x01\x00\x01\x00\xff")


    def test_original_hero_491_timeline_produces_all_declared_frame_snapshots(self):
        from pathlib import Path
        from scripts.swf_definesprite import parse_swf

        source = Path(__file__).resolve().parents[1] / "game.swf"
        parsed = parse_swf(source.read_bytes())
        hero = next(
            sprite for sprite in parsed["sprites"]
            if sprite["character_id"] == 491
        )
        self.assertEqual(hero["declared_frame_count"], 74)
        self.assertEqual(hero["observed_showframe_count"], 74)

        display_list = DisplayList()
        snapshots = display_list.apply_tags(hero["tags"])

        self.assertEqual(len(snapshots), 74)
        self.assertEqual(len(display_list.snapshots), 74)
        self.assertTrue(all(isinstance(frame, dict) for frame in snapshots))
        self.assertTrue(all(depth > 0 for frame in snapshots for depth in frame))


    def test_original_hero_491_frame_boundaries_match_ffdec_snapshot_audit(self):
        """Pin the raw-SWF display-list character changes at audited frame boundaries.

        These are structural placements only; this does not execute the AVM1
        goto-frame actions or claim nested-sprite/rendering parity.
        """
        from pathlib import Path
        from scripts.swf_definesprite import parse_swf

        source = Path(__file__).resolve().parents[1] / "game.swf"
        parsed = parse_swf(source.read_bytes())
        hero = next(
            sprite for sprite in parsed["sprites"]
            if sprite["character_id"] == 491
        )
        display_list = DisplayList()
        snapshots = display_list.apply_tags(hero["tags"])

        # (zero-based frame index, expected CharacterID at depth 1)
        audited_boundaries = (
            (0, 468),
            (1, 470),
            (9, 472),
            (17, 474),
            (18, 476),
            (28, 478),
            (36, 480),
            (37, 482),
            (47, 484),
            (55, 486),
            (56, 488),
            (66, 490),
            (73, 490),
        )
        self.assertEqual(len(snapshots), 74)
        for frame_index, character_id in audited_boundaries:
            with self.subTest(frame_index=frame_index):
                self.assertEqual(
                    snapshots[frame_index],
                    {1: {"character_id": character_id, "matrix": {
                        "scale_x_fixed": 65536,
                        "scale_y_fixed": 65536,
                        "rotate_skew_0_fixed": 0,
                        "rotate_skew_1_fixed": 0,
                        "translate_x_twips": 0,
                        "translate_y_twips": 0,
                        "bytes_consumed": 1,
                    }}},
                )


if __name__ == "__main__":
    unittest.main()

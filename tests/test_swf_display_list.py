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

    def test_decodes_and_preserves_clip_actions_on_place_object2(self):
        clip_actions = (
            struct.pack("<H", 0) + struct.pack("<I", 1)
            + struct.pack("<I", 1) + struct.pack("<I", 2)
            + bytes([4, 0]) + struct.pack("<I", 0)
        )
        payload = bytes([0x82]) + struct.pack("<HH", 1, 491) + clip_actions
        decoded = decode_place_object2_full(payload, swf_version=10)
        self.assertEqual(decoded["clip_actions"]["records"][0]["actions_hex"], "0400")
        self.assertFalse(decoded["clip_actions"]["actions_executed"])

        display_list = DisplayList(swf_version=10)
        display_list.apply_tag(tag(26, payload))
        self.assertEqual(display_list.objects[1]["clip_actions"]["all_event_flags"], 1)

    def test_rejects_malformed_clip_actions_without_mutating_display_list(self):
        payload = bytes([0x82]) + struct.pack("<HH", 1, 491) + b"\x00"
        display_list = DisplayList(swf_version=10)
        with self.assertRaisesRegex(DisplayListError, "invalid PlaceObject2 ClipActions"):
            display_list.apply_tag(tag(26, payload))
        self.assertEqual(display_list.objects, {})

    def test_rejects_zero_depth_and_unexpected_tail(self):
        with self.assertRaises(DisplayListError):
            decode_place_object2_full(b"\x02\x00\x00\x01\x00")
        with self.assertRaises(DisplayListError):
            decode_place_object2_full(b"\x02\x01\x00\x01\x00\xff")


if __name__ == "__main__":
    unittest.main()


class OriginalSwfDisplayListDecoderTests(unittest.TestCase):
    def test_all_original_swf_placeobject2_payloads_decode_with_clip_actions_aware_decoder(self):
        from pathlib import Path
        from scripts.swf_definesprite import parse_swf

        root = Path(__file__).resolve().parents[1]
        swf_path = root / "game.swf"
        self.assertTrue(swf_path.is_file(), "original game.swf must be present in repository checkout")
        parsed = parse_swf(swf_path.read_bytes())
        tag_sets = [parsed["top_level_tags"]]
        tag_sets.extend(sprite["tags"] for sprite in parsed["sprites"])

        samples = []
        clip_action_samples = 0
        for tags in tag_sets:
            for source_tag in tags:
                if source_tag["code"] == 26:
                    payload = bytes.fromhex(source_tag["payload_hex"])
                    samples.append((source_tag["offset"], payload))
                    if payload and payload[0] & 0x80:
                        clip_action_samples += 1

        self.assertGreater(len(samples), 0, "original game.swf must contain PlaceObject2 samples")
        for source_offset, payload in samples:
            with self.subTest(source_offset=source_offset):
                try:
                    decoded = decode_place_object2_full(payload, swf_version=parsed["version"])
                except Exception as exc:
                    self.fail(
                        f"original SWF PlaceObject2 at offset {source_offset} "
                        f"failed ClipActions-aware decode: {exc}"
                    )
                self.assertEqual(decoded.get("bytes_consumed", len(payload)), len(payload))
                self.assertEqual(decoded["has_clip_actions"], "clip_actions" in decoded)

        self.assertGreater(
            clip_action_samples, 0,
            "original game.swf should exercise at least one real HasClipActions record"
        )

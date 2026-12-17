from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
FRAME_PINS = {
    24: (728, "98e293ed7fbfd1c0a6340c53a973fabf0a4c26f235467be6b1f3398469d24196"),
    34: (44, "68fba28365be1e2a113611697ec24e3d96da3e9c3b08b3f6d96644744440972e"),
    35: (30, "6e9dbc778499938292edc758151c4a5095cd0d1ac5361b0d2ebbe057d17b121c"),
    54: (60, "112c9ad7454ad425124e1ccb6481ed71ddba58ad36ebc5dba6639a07f367893c"),
}


class OriginalBattleFrameSourcePins(unittest.TestCase):
    def test_original_swf_identity(self):
        digest = hashlib.sha256((ROOT / "game.swf").read_bytes()).hexdigest()
        self.assertEqual(digest, SWF_SHA256)

    def test_frame_fixtures_match_exact_ffdec_bytes(self):
        for frame, (expected_size, expected_sha) in FRAME_PINS.items():
            with self.subTest(frame=frame):
                path = ROOT / "tests" / "fixtures" / f"original_mt_other_04_frame{frame}.as"
                raw = path.read_bytes()
                self.assertEqual(len(raw), expected_size)
                self.assertIn(b"\\r\\n", raw)
                self.assertNotIn(b"\\n", raw.replace(b"\\r\\n", b""))
                self.assertEqual(hashlib.sha256(raw).hexdigest(), expected_sha)

    def test_frame54_order_is_preserved(self):
        raw = (ROOT / "tests/fixtures/original_mt_other_04_frame54.as").read_bytes()
        self.assertEqual(
            raw,
            b"stop();\\r\\n_root.Display_kill = 2;\\r\\n_root.Now_hp = right_hp;\\r\\n",
        )

    def test_frame24_attack_counterattack_and_exit_branches_are_pinned(self):
        raw = (ROOT / "tests/fixtures/original_mt_other_04_frame24.as").read_bytes()
        source = raw.decode("utf-8").replace("\\r\\n", "\\n")
        required_in_order = [
            "if(left_hp > 0 || right_hp > 0)",
            "if(kill_number % 2 == 0)",
            "kill_max = random(200);",
            "if(kill_max <= _root.Now_life)",
            "left_hp -= kill_right * 2;",
            "left_hp -= kill_right;",
            "if(left_hp < 0)",
            "left_hp = 0;",
            "if(kill_number % 2 == 1)",
            "right_hp -= kill_left;",
            "if(left_hp == 0)",
            "gotoAndPlay(35);",
            "kill_number++",
        ]
        cursor = 0
        for statement in required_in_order:
            with self.subTest(statement=statement):
                position = source.find(statement, cursor)
                self.assertNotEqual(position, -1, statement)
                cursor = position + len(statement)

    def test_frame34_only_loops_while_monster_hp_is_positive(self):
        raw = (ROOT / "tests/fixtures/original_mt_other_04_frame34.as").read_bytes()
        source = raw.decode("utf-8").replace("\\r\\n", "\\n").strip()
        self.assertEqual(
            source,
            "if(left_hp > 0)\\n{\\n   gotoAndPlay(24);\\n}",
        )


if __name__ == "__main__":
    unittest.main()

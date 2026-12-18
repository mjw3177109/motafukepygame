"""Pin the original Button 856 Left/Right callers from the repeated FFDec export."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent / "fixtures"
PINS = {
    "button856_right.as": (181, "2ac9f2e928da3e4e2cf31f4c7962917f098e8589cbd8f0944d322f98f3a4461d", "Right", 2),
    "button856_left.as": (180, "5f9c3b7e0efbd9487368e28714ebf7e25c7d4505fa8619af0ca8b9b5d67c3392", "Left", 1),
}

class Button856LeftRightSourcePins(unittest.TestCase):
    def test_exact_ffdec_bytes_and_crlf_are_pinned(self):
        for filename, (size, digest, _key, _arrow) in PINS.items():
            with self.subTest(filename=filename):
                raw = (ROOT / filename).read_bytes()
                self.assertEqual(len(raw), size)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                self.assertIn(b"\r\n", raw)
                self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))

    def test_both_handlers_use_the_same_four_flag_normal_input_gate(self):
        gate = b"_root.Now_key_flag == 1 && _root.Display_list == 0 && _root.Display_jump == 0 && _root.Display_text == 0"
        for filename in PINS:
            with self.subTest(filename=filename):
                raw = (ROOT / filename).read_bytes()
                self.assertEqual(raw.count(gate), 1)

    def test_left_and_right_dispatch_to_distinct_original_arrow_ids(self):
        for filename, (_size, _digest, key, arrow) in PINS.items():
            with self.subTest(filename=filename):
                raw = (ROOT / filename).read_bytes()
                self.assertIn(f'on(keyPress "<{key}>")'.encode(), raw)
                self.assertIn(f"_root.Move_arrow({arrow});".encode(), raw)

if __name__ == "__main__":
    unittest.main()

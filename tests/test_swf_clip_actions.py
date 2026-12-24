import unittest

from scripts.swf_clip_actions import ClipActionsFormatError, parse_clip_actions


def u16(value):
    return value.to_bytes(2, "little")


def u32(value):
    return value.to_bytes(4, "little")


class ClipActionsTests(unittest.TestCase):
    def test_parses_swf6_event_record_and_end_markers(self):
        payload = (
            u16(0) + u32(1) +
            u32(1) + u32(2) + bytes([0x04, 0x00]) +
            u32(0)
        )
        result = parse_clip_actions(payload, swf_version=6)
        self.assertEqual(result["all_event_flags"], 1)
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual(result["records"][0]["actions_hex"], "0400")
        self.assertIsNone(result["records"][0]["key_code"])
        self.assertEqual(result["bytes_consumed"], len(payload))
        self.assertFalse(result["actions_executed"])

    def test_parses_swf6_keypress_keycode_inside_action_record_size(self):
        flags = 1 << 17
        payload = (
            u16(0) + u32(flags) +
            u32(flags) + u32(3) + bytes([0x41, 0x04, 0x00]) +
            u32(0)
        )
        result = parse_clip_actions(payload, swf_version=6)
        self.assertEqual(result["records"][0]["key_code"], 0x41)
        self.assertEqual(result["records"][0]["actions_hex"], "0400")
        self.assertEqual(result["records"][0]["action_record_size"], 3)

    def test_parses_swf5_ui16_event_flags_and_end_flag(self):
        payload = (
            u16(0) + u16(0x80) +
            u16(0x80) + u32(2) + bytes([0x04, 0x00]) +
            u16(0)
        )
        result = parse_clip_actions(payload, swf_version=5)
        self.assertEqual(result["all_event_flags"], 0x80)
        self.assertIsNone(result["records"][0]["key_code"])
        self.assertEqual(result["bytes_consumed"], len(payload))

    def test_rejects_nonzero_reserved(self):
        with self.assertRaisesRegex(ClipActionsFormatError, "Reserved must be zero"):
            parse_clip_actions(u16(1) + u32(0), swf_version=6)

    def test_rejects_reserved_bits_in_all_event_flags(self):
        # Bit 19 is reserved in the SWF 6+ CLIPEVENTFLAGS word.
        payload = u16(0) + u32(1 << 19) + u32(0)
        with self.assertRaisesRegex(ClipActionsFormatError, "AllEventFlags contains reserved"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_reserved_bits_in_record_event_flags(self):
        # AllEventFlags is valid; the individual record illegally sets reserved bit 19.
        flags = (1 << 19) | 1
        payload = u16(0) + u32(1) + u32(flags) + u32(2) + b"\\x04\\x00" + u32(0)
        with self.assertRaisesRegex(ClipActionsFormatError, "ClipActionRecord EventFlags contains reserved"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_all_event_flags_mismatch(self):
        payload = u16(0) + u32(1) + u32(2) + u32(1) + b"\\x04" + u32(0)
        with self.assertRaisesRegex(ClipActionsFormatError, "does not match"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_record_overrun(self):
        payload = u16(0) + u32(1) + u32(1) + u32(100) + b"\\x04" + u32(0)
        with self.assertRaisesRegex(ClipActionsFormatError, "exceeds ClipActions boundary"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_truncated_end_flag(self):
        payload = u16(0) + u32(1) + u32(1) + u32(1) + b"\\x04"
        with self.assertRaisesRegex(ClipActionsFormatError, "ClipActionRecord EventFlags / ClipActionEndFlag"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_truncated_record_header_after_nonzero_flags(self):
        payload = u16(0) + u32(1) + u32(1) + u32(1) + b"\\x04" + u32(1)
        with self.assertRaisesRegex(ClipActionsFormatError, "truncated ClipActionRecord ActionRecordSize"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_keypress_record_without_keycode_and_actions(self):
        flags = 1 << 17
        payload = u16(0) + u32(flags) + u32(flags) + u32(1) + b"\\x41" + u32(0)
        with self.assertRaisesRegex(ClipActionsFormatError, "requires KeyCode and Actions"):
            parse_clip_actions(payload, swf_version=6)

    def test_rejects_clip_actions_before_swf5(self):
        with self.assertRaisesRegex(ClipActionsFormatError, "requires SWF version 5"):
            parse_clip_actions(b"", swf_version=4)


if __name__ == "__main__":
    unittest.main()

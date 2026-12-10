import struct
import unittest

from tools.parse_avm1_function import parse_define_function, parse_define_function2


class DefineFunctionPayloadTests(unittest.TestCase):
    def test_parses_header_and_isolates_exact_body(self):
        body = bytes.fromhex("9601001700")
        payload = b"Case_buy_02\0" + struct.pack("<H", 2) + b"item\0price\0" + struct.pack("<H", len(body)) + body
        result = parse_define_function(payload)
        self.assertEqual(result["name"], "Case_buy_02")
        self.assertEqual(result["parameters"], ["item", "price"])
        self.assertEqual(result["code_size"], len(body))
        self.assertEqual(result["code_hex"], body.hex())

    def test_rejects_unterminated_function_name(self):
        with self.assertRaisesRegex(ValueError, "unterminated DefineFunction name"):
            parse_define_function(b"no-null")

    def test_rejects_invalid_utf8_function_name(self):
        with self.assertRaisesRegex(ValueError, "invalid UTF-8 in DefineFunction name"):
            parse_define_function(b"\xff\0\0\0\0\0")

    def test_rejects_invalid_utf8_parameter_name(self):
        with self.assertRaisesRegex(ValueError, "invalid UTF-8 in DefineFunction parameter 0"):
            parse_define_function(b"f\0\x01\x00\xff\0\0\0")

    def test_rejects_truncated_parameter_count(self):
        with self.assertRaisesRegex(ValueError, "parameter count"):
            parse_define_function(b"f\0\x01")

    def test_rejects_unterminated_parameter(self):
        with self.assertRaisesRegex(ValueError, "parameter 0"):
            parse_define_function(b"f\0\x01\x00abc")

    def test_rejects_code_size_overrun(self):
        with self.assertRaisesRegex(ValueError, "code exceeds"):
            parse_define_function(b"f\0\x00\x00\x05\x00\x00")

    def test_rejects_trailing_bytes(self):
        with self.assertRaisesRegex(ValueError, "trailing bytes"):
            parse_define_function(b"f\0\x00\x00\x00\x00x")

    def test_parses_define_function2_registers_flags_and_body(self):
        body = bytes.fromhex("17")
        payload = (
            b"buy\0" + struct.pack("<H", 1) + bytes([4])
            + struct.pack("<H", 0x0082)  # preloadRoot + preloadThis
            + bytes([3]) + b"item\0"
            + struct.pack("<H", len(body)) + body
        )
        result = parse_define_function2(payload)
        self.assertEqual(result["name"], "buy")
        self.assertEqual(result["parameters"], [{"register": 3, "name": "item"}])
        self.assertEqual(result["register_count"], 4)
        self.assertTrue(result["flags"]["preload_root"])
        self.assertTrue(result["flags"]["preload_this"])
        self.assertEqual(result["code_hex"], body.hex())

    def test_define_function2_rejects_reserved_flag_bits(self):
        payload = b"f\0" + struct.pack("<H", 0) + bytes([1]) + struct.pack("<H", 0x0200) + b"\0\0"
        with self.assertRaisesRegex(ValueError, "reserved"):
            parse_define_function2(payload)

    def test_define_function2_rejects_conflicting_preload_and_suppress(self):
        payload = b"f\0" + struct.pack("<H", 0) + bytes([1]) + struct.pack("<H", 0x0080 | 0x0040) + b"\0\0"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            parse_define_function2(payload)

    def test_define_function2_rejects_truncated_register_parameter(self):
        payload = b"f\0" + struct.pack("<H", 1) + bytes([2]) + struct.pack("<H", 0) + b"\x01"
        with self.assertRaisesRegex(ValueError, "parameter 0"):
            parse_define_function2(payload)

    def test_define_function2_rejects_parameter_register_above_register_count(self):
        payload = (
            b"f\0" + struct.pack("<H", 1) + bytes([1])
            + struct.pack("<H", 0) + bytes([2]) + b"item\0"
            + struct.pack("<H", 1) + b"\x17"
        )
        with self.assertRaisesRegex(ValueError, "register 2 exceeds RegisterCount 1"):
            parse_define_function2(payload)

    def test_define_function2_allows_parameter_register_zero(self):
        payload = (
            b"f\0" + struct.pack("<H", 1) + bytes([0])
            + struct.pack("<H", 0) + bytes([0]) + b"item\0"
            + struct.pack("<H", 1) + b"\x17"
        )
        result = parse_define_function2(payload)
        self.assertEqual(result["parameters"], [{"register": 0, "name": "item"}])


if __name__ == "__main__":
    unittest.main()

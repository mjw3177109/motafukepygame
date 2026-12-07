import struct
import unittest

from tools.parse_avm1_function import parse_define_function


class DefineFunctionPayloadTests(unittest.TestCase):
    def test_parses_header_and_isolates_exact_body(self):
        body = bytes.fromhex("9601001700")
        payload = (
            b"Case_buy_02\\0"
            + struct.pack("<H", 2)
            + b"item\\0price\\0"
            + struct.pack("<H", len(body))
            + body
        )
        result = parse_define_function(payload)
        self.assertEqual(result["name"], "Case_buy_02")
        self.assertEqual(result["parameters"], ["item", "price"])
        self.assertEqual(result["code_size"], len(body))
        self.assertEqual(result["code_hex"], body.hex())

    def test_rejects_unterminated_function_name(self):
        with self.assertRaisesRegex(ValueError, "unterminated DefineFunction name"):
            parse_define_function(b"no-null")

    def test_rejects_truncated_parameter_count(self):
        with self.assertRaisesRegex(ValueError, "parameter count"):
            parse_define_function(b"f\\0\\x01")

    def test_rejects_unterminated_parameter(self):
        with self.assertRaisesRegex(ValueError, "parameter 0"):
            parse_define_function(b"f\\0\\x01\\x00abc")

    def test_rejects_code_size_overrun(self):
        with self.assertRaisesRegex(ValueError, "code exceeds"):
            parse_define_function(b"f\\0\\x00\\x00\\x05\\x00\\x00")

    def test_rejects_trailing_bytes(self):
        with self.assertRaisesRegex(ValueError, "trailing bytes"):
            parse_define_function(b"f\\0\\x00\\x00\\x00\\x00x")


if __name__ == "__main__":
    unittest.main()

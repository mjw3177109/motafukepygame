"""Regression: nested DefineFunction bodies inherit the enclosing AVM1 ConstantPool."""
import struct
import unittest

from tools.decode_avm1_actions import decode_actions


def _long_action(opcode: int, payload: bytes) -> bytes:
    return bytes([opcode]) + struct.pack("<H", len(payload)) + payload


class NestedConstantPoolTest(unittest.TestCase):
    def test_nested_function_resolves_outer_constant8(self):
        pool_payload = struct.pack("<H", 1) + b"money\\0"
        pool = _long_action(0x88, pool_payload)

        # Nested body: Push(Constant8 0). Function bodies are bounded by CodeSize;
        # they do not need an ActionEnd record.
        nested_body = _long_action(0x96, bytes([8, 0]))
        function_payload = (
            b"nested\\0"
            + struct.pack("<H", 0)
            + struct.pack("<H", len(nested_body))
            + nested_body
        )
        define_function = _long_action(0x9B, function_payload)
        outer_stream = pool + define_function + b"\\x00"

        records = decode_actions(outer_stream)
        nested_actions = records[1]["function"]["actions"]
        self.assertEqual(
            nested_actions[0]["push_values"][0]["constant_value"],
            "money",
        )
        self.assertEqual(records[0]["constant_pool"], ["money"])


if __name__ == "__main__":
    unittest.main()

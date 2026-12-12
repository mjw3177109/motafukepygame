import unittest

from tools.avm1_stack_trace import (
    AVM1StackError,
    UnsupportedAVM1Opcode,
    trace_actions,
)


def action(index, name, opcode, **extra):
    return {"offset": index, "name": name, "opcode": opcode, **extra}


class AVM1StackTraceTests(unittest.TestCase):
    def test_variable_round_trip_and_arithmetic(self):
        actions = [
            action(0, "Push", 0x96, push_values=[
                {"type": 0, "value": "Now_money"},
                {"type": 7, "value": 120},
            ]),
            action(1, "SetVariable", 0x1D),
            action(2, "Push", 0x96, push_values=[
                {"type": 0, "value": "Now_money"},
            ]),
            action(3, "GetVariable", 0x1C),
            action(4, "Push", 0x96, push_values=[{"type": 7, "value": 20}]),
            action(5, "Subtract", 0x0B),
        ]
        result = trace_actions(actions)
        self.assertEqual(result["variables"]["Now_money"], 120)
        self.assertEqual(result["stack"], [100])
        self.assertEqual(result["steps"], 6)

    def test_conditional_branch_uses_decoded_record_index(self):
        actions = [
            action(0, "Push", 0x96, push_values=[{"type": 5, "value": False}]),
            action(1, "If", 0x9D, branch_target_record_index=3),
            action(2, "Push", 0x96, push_values=[{"type": 7, "value": 1}]),
            action(3, "Push", 0x96, push_values=[{"type": 7, "value": 2}]),
        ]
        self.assertEqual(trace_actions(actions)["stack"], [1, 2])

    def test_unsupported_action_fails_closed_with_offset(self):
        with self.assertRaisesRegex(UnsupportedAVM1Opcode, "CallMethod.*offset 41"):
            trace_actions([action(41, "CallMethod", 0x52)])

    def test_stack_underflow_is_reported_with_offset(self):
        with self.assertRaisesRegex(AVM1StackError, "offset 77"):
            trace_actions([action(77, "Pop", 0x17)])


if __name__ == "__main__":
    unittest.main()

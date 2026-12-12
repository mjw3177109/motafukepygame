import unittest

from tools.avm1_stack_trace import _strict_equal, trace_actions


class AVM1StrictEqualsTests(unittest.TestCase):
    def test_integer_and_double_representations_are_same_number_type(self):
        self.assertTrue(_strict_equal(1, 1.0))
        self.assertTrue(_strict_equal(-0.0, 0))

    def test_boolean_is_not_a_number(self):
        self.assertFalse(_strict_equal(True, 1))
        self.assertFalse(_strict_equal(False, 0))

    def test_nan_is_not_strictly_equal_to_itself(self):
        self.assertFalse(_strict_equal(float("nan"), float("nan")))

    def test_strict_equals_opcode_uses_avm1_number_semantics(self):
        actions = [
            {"offset": 0, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 7, "value": 1}]},
            {"offset": 1, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 6, "value": 1.0}]},
            {"offset": 2, "name": "StrictEquals", "opcode": 0x66},
        ]
        self.assertEqual(trace_actions(actions)["stack"], [True])


if __name__ == "__main__":
    unittest.main()

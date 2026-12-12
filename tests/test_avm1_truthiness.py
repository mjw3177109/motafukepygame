import math
import unittest

from tools.avm1_stack_trace import _truthy, trace_actions


class AVM1TruthinessTests(unittest.TestCase):
    def test_nan_is_false_for_avm1_if(self):
        actions = [
            {"offset": 0, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 6, "value": math.nan}]},
            {"offset": 1, "name": "If", "opcode": 0x9D,
             "branch_target_record_index": 3},
            {"offset": 2, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 7, "value": 1}]},
            {"offset": 3, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 7, "value": 2}]},
        ]
        self.assertEqual(trace_actions(actions)["stack"], [1, 2])

    def test_primitive_truthiness_boundaries(self):
        for value in (None, False, 0, -0.0, "", math.nan):
            with self.subTest(value=value):
                self.assertFalse(_truthy(value))
        for value in (True, 1, -1, 0.5, "0", "false", [], {}):
            with self.subTest(value=value):
                self.assertTrue(_truthy(value))


if __name__ == "__main__":
    unittest.main()

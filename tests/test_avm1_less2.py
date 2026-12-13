"""Verify the numeric Less2 and primitive Not subsets on original shop bytes."""
import json
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions
from tools.recover_avm1_function_envelope import recover_define_function_envelope
from tools.avm1_stack_trace import AVM1StackError, AVM1_UNDEFINED, trace_actions

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


def _case_buy_actions():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    raw = bytes.fromhex(fixture["action_hex"])
    outer = decode_actions(raw[:157], require_end=False)
    envelope = recover_define_function_envelope(raw, 157)
    return decode_actions(
        bytes.fromhex(envelope["code_hex"]),
        require_end=False,
        initial_constant_pool=outer[0]["constant_pool"],
    )


class AVM1Less2Tests(unittest.TestCase):
    def test_first_real_case_buy_numeric_comparison(self):
        actions = _case_buy_actions()
        self.assertEqual(
            [(a["offset"], a["name"]) for a in actions[:6]],
            [(0, "Push"), (5, "GetVariable"), (6, "Push"),
             (11, "GetMember"), (12, "Push"), (20, "Less2")],
        )
        result = trace_actions(
            actions[:6],
            variables={"_root": {"Now_money": 275}},
        )
        self.assertEqual(result["stack"], [False])
        self.assertEqual(result["steps"], 6)
        self.assertEqual(result["trace"][-1]["offset"], 20)
        self.assertEqual(result["trace"][-1]["action"], "Less2")

    def test_numeric_less2_boundaries(self):
        def run(left, right):
            return trace_actions([
                {"offset": 0, "name": "Push", "opcode": 0x96,
                 "push_values": [{"type": 7, "value": left}]},
                {"offset": 1, "name": "Push", "opcode": 0x96,
                 "push_values": [{"type": 6, "value": float(right)}]},
                {"offset": 2, "name": "Less2", "opcode": 0x48},
            ])["stack"]
        self.assertEqual(run(24, 25), [True])
        self.assertEqual(run(25, 25), [False])
        self.assertEqual(run(26, 25), [False])

    def test_less2_rejects_unverified_coercion(self):
        actions = [
            {"offset": 0, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 0, "value": "24"}]},
            {"offset": 1, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 7, "value": 25}]},
            {"offset": 2, "name": "Less2", "opcode": 0x48},
        ]
        with self.assertRaisesRegex(AVM1StackError, "non-numeric Less2"):
            trace_actions(actions)


class AVM1NotTests(unittest.TestCase):
    def test_first_real_case_buy_prefix_reaches_not(self):
        actions = _case_buy_actions()
        self.assertEqual(
            [(a["offset"], a["name"]) for a in actions[:7]][-2:],
            [(20, "Less2"), (21, "Not")],
        )
        result = trace_actions(
            actions[:7],
            variables={"_root": {"Now_money": 275}},
        )
        self.assertEqual(result["stack"], [True])
        self.assertEqual(result["steps"], 7)
        self.assertEqual(result["trace"][-1]["offset"], 21)
        self.assertEqual(result["trace"][-1]["action"], "Not")

    def test_not_uses_primitive_truthiness_edges(self):
        def run(value):
            if value is AVM1_UNDEFINED:
                kind, encoded = 3, None
            elif value is None:
                kind, encoded = 2, None
            elif type(value) is bool:
                kind, encoded = 5, value
            elif type(value) is str:
                kind, encoded = 0, value
            elif type(value) is float:
                kind, encoded = 6, value
            else:
                kind, encoded = 7, value
            return trace_actions([
                {"offset": 0, "name": "Push", "opcode": 0x96,
                 "push_values": [{"type": kind, "value": encoded}]},
                {"offset": 1, "name": "Not", "opcode": 0x12},
            ])["stack"]
        self.assertEqual(run(False), [True])
        self.assertEqual(run(True), [False])
        self.assertEqual(run(0), [True])
        self.assertEqual(run(7), [False])
        self.assertEqual(run(""), [True])
        self.assertEqual(run("x"), [False])
        self.assertEqual(run(float("nan")), [True])
        self.assertEqual(run(None), [True])
        self.assertEqual(run(AVM1_UNDEFINED), [True])

    def test_not_treats_objects_as_truthy_without_python_equality(self):
        class EqualityBomb:
            def __eq__(self, other):
                raise AssertionError("object equality must not run during ToBoolean")

        self.assertEqual(
            trace_actions([
                {"offset": 0, "name": "Push", "opcode": 0x96,
                 "push_values": [{"type": 7, "value": EqualityBomb()}]},
                {"offset": 1, "name": "Not", "opcode": 0x12},
            ])["stack"],
            [False],
        )
        self.assertEqual(self._run_object({"x": 1}), [False])
        self.assertEqual(self._run_object([0]), [False])

    @staticmethod
    def _run_object(value):
        return trace_actions([
            {"offset": 0, "name": "Push", "opcode": 0x96,
             "push_values": [{"type": 7, "value": value}]},
            {"offset": 1, "name": "Not", "opcode": 0x12},
        ])["stack"]

    def test_not_stack_underflow_fails_closed(self):
        with self.assertRaisesRegex(AVM1StackError, "stack underflow"):
            trace_actions([{"offset": 9, "name": "Not", "opcode": 0x12}])


if __name__ == "__main__":
    unittest.main()

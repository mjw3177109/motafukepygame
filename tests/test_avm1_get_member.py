"""Exercise GetMember on the first real Case_buy_01 instruction prefix.

The input records are decoded from the pinned original SWF Frame 2 fixture.
Only own-property lookup on an explicit plain dictionary is implemented here;
prototype lookup, display objects and arbitrary ActionScript objects remain
unsupported and fail closed.
"""
import json
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions
from tools.recover_avm1_function_envelope import recover_define_function_envelope
from tools.avm1_stack_trace import AVM1StackError, trace_actions

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame2_action_payload.json"


def _case_buy_actions():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    raw = bytes.fromhex(fixture["action_hex"])
    outer = decode_actions(raw[:157], require_end=False)
    pool = outer[0]["constant_pool"]
    envelope = recover_define_function_envelope(raw, 157)
    return decode_actions(
        bytes.fromhex(envelope["code_hex"]),
        require_end=False,
        initial_constant_pool=pool,
    )


class AVM1GetMemberTests(unittest.TestCase):
    def test_first_real_case_buy_prefix_reads_root_now_money(self):
        actions = _case_buy_actions()
        self.assertEqual([a["name"] for a in actions[:4]],
                         ["Push", "GetVariable", "Push", "GetMember"])
        result = trace_actions(
            actions[:4],
            variables={"_root": {"Now_money": 275}},
        )
        self.assertEqual(result["stack"], [275])
        self.assertEqual(result["steps"], 4)
        self.assertEqual(result["trace"][-1]["offset"], 11)
        self.assertEqual(result["trace"][-1]["action"], "GetMember")

    def test_get_member_fails_closed_for_non_plain_object(self):
        with self.assertRaisesRegex(AVM1StackError, "verified plain object"):
            trace_actions(
                [
                    {"offset": 0, "name": "Push", "opcode": 0x96,
                     "push_values": [{"type": 0, "value": "not-an-object"}]},
                    {"offset": 1, "name": "Push", "opcode": 0x96,
                     "push_values": [{"type": 0, "value": "field"}]},
                    {"offset": 2, "name": "GetMember", "opcode": 0x4E},
                ]
            )

    def test_get_member_fails_closed_for_missing_own_property(self):
        with self.assertRaisesRegex(AVM1StackError, "unbound AVM1 member"):
            trace_actions(
                [
                    {"offset": 0, "name": "Push", "opcode": 0x96,
                     "push_values": [{"type": 0, "value": "object"}]},
                    {"offset": 1, "name": "GetVariable", "opcode": 0x1C},
                    {"offset": 2, "name": "Push", "opcode": 0x96,
                     "push_values": [{"type": 0, "value": "missing"}]},
                    {"offset": 3, "name": "GetMember", "opcode": 0x4E},
                ],
                variables={"object": {}},
            )


if __name__ == "__main__":
    unittest.main()

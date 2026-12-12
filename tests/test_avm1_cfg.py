"""Regression tests for structural CFG recovery of SetLineDisplay."""
import json
import unittest
from pathlib import Path

from tools.build_avm1_cfg import build_cfg
from tools.build_original_action_inventory import inventory
from tools.recover_avm1_function_envelope import recover_define_function_envelope

ROOT = Path(__file__).resolve().parents[1]


class Avm1CfgTests(unittest.TestCase):
    def test_synthetic_jump_and_conditional_edges(self):
        # NextFrame; If(+0 to End); NextFrame; End.
        code = bytes([0x04, 0x9D, 0x02, 0x00, 0x01, 0x00, 0x04, 0x00])
        cfg = build_cfg(code)
        self.assertEqual(cfg["instruction_count"], 4)
        self.assertEqual(cfg["branch_count"], 1)
        self.assertEqual(cfg["block_count"], 3)
        self.assertEqual(cfg["blocks"][0]["successors"], [
            {"kind": "if_true", "to": "b002"},
            {"kind": "if_false", "to": "b001"},
        ])
        self.assertFalse(cfg["semantic_execution"])

    def test_jump_has_no_fallthrough_edge(self):
        # Jump from offset 0 to offset 4; skipped NextFrame at offset 4 is
        # still a block leader and can be a branch destination.
        code = bytes([0x99, 0x02, 0x00, 0x01, 0x00, 0x04, 0x00])
        cfg = build_cfg(code)
        self.assertEqual(cfg["blocks"][0]["successors"],
                         [{"kind": "jump", "to": "b002"}])

    def test_rejects_branch_into_operand(self):
        with self.assertRaisesRegex(ValueError, "non-boundary"):
            build_cfg(bytes([0x99, 0x02, 0x00, 0xFF, 0xFF, 0x04, 0x00]))

    def test_real_set_line_display_has_complete_structural_cfg(self):
        fixture = json.loads((ROOT / "data/original_frame4346_set_line_display_raw_evidence_v1.json").read_text())
        raw = (ROOT / "game.swf").read_bytes()
        index = inventory(raw)
        source = fixture["source"]
        tag = next(r for r in index["records"] if r["container"] == "root"
                   and r["frame"] == 4346 and r["tag_offset"] == source["tag_offset"])
        payload = bytes.fromhex(tag["payload_hex"])
        recovered = recover_define_function_envelope(payload, fixture["function"]["action_offset"])
        cfg = build_cfg(bytes.fromhex(recovered["code_hex"]))
        self.assertEqual(cfg["code_size"], 3064)
        self.assertEqual(cfg["instruction_count"], 984)
        self.assertEqual(cfg["branch_count"], 79)
        self.assertGreater(cfg["block_count"], 1)
        block_ids = {b["id"] for b in cfg["blocks"]}
        self.assertTrue(all(edge["to"] in block_ids for b in cfg["blocks"]
                            for edge in b["successors"]))
        self.assertFalse(cfg["semantic_execution"])
        self.assertFalse(cfg["gameplay_parity_verified"])


if __name__ == "__main__":
    unittest.main()

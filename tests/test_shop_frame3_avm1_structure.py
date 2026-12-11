"""Fail-closed regression for the anomalous DefineFunction record in Frame 3.

The source bytes contain an ActionDefineFunction header whose ActionLength
ends immediately after CodeSize, while CodeSize claims 691 bytes. Until the
SWF/FFDec boundary discrepancy is independently resolved, do not decode the
following bytes as either a function body or root-level actions.
"""
import json
import struct
import unittest
from pathlib import Path

from tools.decode_avm1_actions import decode_actions

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/original_shop_frame3_action_payload.json"


class ShopFrame3Avm1StructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.source = fixture["source"]
        cls.payload = bytes.fromhex(fixture["action_hex"])

    def test_source_fixture_identity_and_action_record_header(self):
        self.assertEqual(len(self.payload), 880)
        self.assertEqual(self.source["sprite_id"], 671)
        self.assertEqual(self.source["frame_number"], 3)
        self.assertEqual(self.source["payload_length"], len(self.payload))
        self.assertEqual(
            __import__("hashlib").sha256(self.payload).hexdigest(),
            self.source["action_sha256"],
        )
        # The anomalous ActionDefineFunction begins at action-stream offset 157.
        self.assertEqual(self.payload[157], 0x9B)
        action_length = struct.unpack_from("<H", self.payload, 158)[0]
        self.assertEqual(action_length, 16)

    def test_define_function_codesize_exceeds_its_actionrecord_payload(self):
        record_payload = self.payload[160:160 + 16]
        nul = record_payload.index(0)
        self.assertEqual(record_payload[:nul], b"Case_buy_02")
        pos = nul + 1
        parameter_count = struct.unpack_from("<H", record_payload, pos)[0]
        pos += 2
        self.assertEqual(parameter_count, 0)
        code_size = struct.unpack_from("<H", record_payload, pos)[0]
        pos += 2
        self.assertEqual(code_size, 691)
        self.assertEqual(pos, len(record_payload))
        self.assertGreater(code_size, len(record_payload) - pos)

    def test_generic_decoder_rejects_the_record_without_reinterpreting_following_bytes(self):
        with self.assertRaisesRegex(ValueError, "DefineFunction code exceeds declared payload"):
            decode_actions(self.payload)

    def test_semantic_interpretation_remains_disabled(self):
        self.assertIs(self.source["semantic_interpretation"], False)


if __name__ == "__main__":
    unittest.main()

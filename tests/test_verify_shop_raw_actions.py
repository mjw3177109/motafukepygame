import copy
import unittest

from tools.verify_shop_raw_actions import verify


SWF = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
PINS = {
    "source": {"swf_sha256": SWF},
    "raw_action_payloads": {
        "swf_sha256": SWF,
        "frames": {
            "2": {"tag_code": 12, "tag_body_offset": 617756, "payload_body_offset": 617762, "payload_length": 880,
                  "action_sha256": "ab93fcdde508526175c675179b2ec3c161faeaacc93c0ab9071c4143e2d13819"},
            "4": {"tag_code": 12, "tag_body_offset": 619618, "payload_body_offset": 619624, "payload_length": 932,
                  "action_sha256": "b49fe6715d255baab872ea789fa38c97968c56ad57835dfb284eb8d3139b3c56"},
        },
    },
}


def report(frame, pin):
    return {"swf_sha256": SWF, "sprite_id": 671, "frame_number": frame,
            "actions": [{"tag_code": pin["tag_code"],\n                         "tag_body_offset": pin["tag_body_offset"],
                         "payload_body_offset": pin["payload_body_offset"],
                         "payload_length": pin["payload_length"],
                         "action_sha256": pin["action_sha256"]}]}


class VerifyShopRawActionsTests(unittest.TestCase):
    def test_accepts_exact_original_frame_payloads(self):
        result = verify(report(2, PINS["raw_action_payloads"]["frames"]["2"]),
                        report(4, PINS["raw_action_payloads"]["frames"]["4"]), PINS)
        self.assertTrue(result["verified"])
        self.assertFalse(result["semantic_interpretation"])
        self.assertEqual([x["frame"] for x in result["frames"]], [2, 4])

    def test_rejects_changed_payload_digest(self):
        bad = report(4, PINS["raw_action_payloads"]["frames"]["4"])
        bad["actions"][0]["action_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "action_sha256"):
            verify(report(2, PINS["raw_action_payloads"]["frames"]["2"]), bad, PINS)

    def test_rejects_wrong_frame_identity(self):
        bad = report(2, PINS["raw_action_payloads"]["frames"]["2"])
        bad["frame_number"] = 3
        with self.assertRaisesRegex(ValueError, "wrong sprite/frame"):
            verify(bad, report(4, PINS["raw_action_payloads"]["frames"]["4"]), PINS)

    def test_rejects_wrong_source_swf(self):
        bad = copy.deepcopy(PINS)
        bad["source"]["swf_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "pinned SWF"):
            verify(report(2, PINS["raw_action_payloads"]["frames"]["2"]),
                   report(4, PINS["raw_action_payloads"]["frames"]["4"]), bad)


if __name__ == "__main__":
    unittest.main()

"""Fail-closed verification of raw Sprite 671 shop action payloads.

The expected digests are pinned from the original SWF, not FFDec exports.
This verifies extraction identity only; it does not interpret AVM1 semantics.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def verify(frame2: dict, frame4: dict, expected: dict) -> dict:
    source = expected["source"]
    pins = expected["raw_action_payloads"]
    reports = {2: frame2, 4: frame4}
    if source.get("swf_sha256") != pins.get("swf_sha256"):
        raise ValueError("pinned SWF SHA256 mismatch")
    checked = []
    for frame in (2, 4):
        report = reports[frame]
        if report.get("swf_sha256") != pins["swf_sha256"]:
            raise ValueError(f"frame {frame}: SWF SHA256 mismatch")
        if report.get("sprite_id") != 671 or report.get("frame_number") != frame:
            raise ValueError(f"frame {frame}: wrong sprite/frame identity")
        actions = report.get("actions")
        if not isinstance(actions, list) or len(actions) != 1:
            raise ValueError(f"frame {frame}: expected exactly one DoAction payload")
        action = actions[0]
        pin = pins["frames"][str(frame)]
        for field in ("tag_code", "tag_body_offset", "payload_body_offset", "payload_length", "action_sha256"):
            if action.get(field) != pin[field]:
                raise ValueError(f"frame {frame}: {field} does not match original SWF pin")
        if action.get("action_sha256") != pin["action_sha256"]:
            raise ValueError(f"frame {frame}: raw payload digest mismatch")
        checked.append({"frame": frame, "payload_length": action["payload_length"],
                        "action_sha256": action["action_sha256"]})
    return {"verified": True, "semantic_interpretation": False, "sprite_id": 671,
            "swf_sha256": pins["swf_sha256"], "frames": checked}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame2", type=Path, required=True)
    parser.add_argument("--frame4", type=Path, required=True)
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(json.loads(args.frame2.read_text(encoding="utf-8")),
                    json.loads(args.frame4.read_text(encoding="utf-8")),
                    json.loads(args.expected.read_text(encoding="utf-8")))
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()

"""Export a deterministic structural audit of one DefineSprite timeline.

This report records reducer snapshots and source tag provenance. It is not a
renderer output and does not claim AVM1 execution or visual Flash parity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.swf_definesprite import parse_swf
from scripts.swf_display_list import DisplayList


def _decode_frame_label(payload: bytes) -> dict[str, Any]:
    label, separator, tail = payload.partition(b"\x00")
    if not separator:
        raise ValueError("FrameLabel payload is not null-terminated")
    try:
        value = label.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("FrameLabel is not valid UTF-8") from exc
    return {"label": value, "trailing_bytes_hex": tail.hex()}


def _preserve_do_action(payload: bytes) -> dict[str, Any]:
    # Preserve the complete AVM1 action stream. Do not infer frame targets until
    # the ActionRecord boundaries and UI16 operands are independently decoded.
    if not payload:
        raise ValueError("DoAction payload must not be empty")
    return {
        "payload_hex": payload.hex(),
        "payload_length": len(payload),
        "semantic_decode": "not_attempted",
    }


def build_sprite_timeline_audit(swf_bytes: bytes, character_id: int) -> dict[str, Any]:
    parsed = parse_swf(swf_bytes)
    matches = [s for s in parsed["sprites"] if s["character_id"] == character_id]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one Sprite CharacterID {character_id}, found {len(matches)}")
    sprite = matches[0]
    reducer = DisplayList()
    snapshots = reducer.apply_tags(sprite["tags"])

    frame_labels = []
    goto_frame_actions = []
    for tag in sprite["tags"]:
        payload = bytes.fromhex(tag["payload_hex"])
        if tag["code"] == 43:
            frame_labels.append({
                "source_frame_index": tag["frame_index"],
                "tag_offset_uncompressed": tag["offset"],
                **_decode_frame_label(payload),
            })
        elif tag["code"] == 12:
            goto_frame_actions.append({
                "source_frame_index": tag["frame_index"],
                "tag_offset_uncompressed": tag["offset"],
                **_preserve_do_action(payload),
            })

    inventory = Counter(str(tag["code"]) for tag in sprite["tags"])
    frames = []
    for index, objects in enumerate(snapshots):
        frames.append({
            "frame_index": index,
            "objects": [
                {"depth": depth, **objects[depth]}
                for depth in sorted(objects)
            ],
        })

    return {
        "schema_version": 1,
        "report_kind": "swf_define_sprite_display_list_audit",
        "acceptance_boundary": (
            "Structural reducer snapshots only; DoAction bytes are preserved but not decoded; no AVM1 execution, nested-sprite "
            "playback, renderer output, or visual equivalence is asserted."
        ),
        "source": {
            "sha256": hashlib.sha256(swf_bytes).hexdigest(),
            "signature": parsed["signature"],
            "swf_version": parsed["version"],
            "uncompressed_length": parsed["file_length"],
            "frame_rate": parsed["frame_rate"],
        },
        "sprite": {
            "character_id": sprite["character_id"],
            "parent_character_id": sprite["parent_character_id"],
            "path": sprite["path"],
            "nesting_depth": sprite["nesting_depth"],
            "tag_offset_uncompressed": sprite["tag_offset"],
            "declared_frame_count": sprite["declared_frame_count"],
            "observed_showframe_count": sprite["observed_showframe_count"],
            "snapshot_count": len(snapshots),
        },
        "frame_labels": frame_labels,
        "do_action_records": goto_frame_actions,
        "tag_inventory": {
            "counts_by_code": dict(sorted(inventory.items(), key=lambda item: int(item[0]))),
            "records": [
                {
                    "code": tag["code"],
                    "tag_offset_uncompressed": tag["offset"],
                    "payload_offset_uncompressed": tag["payload_offset"],
                    "payload_length": tag["length"],
                    "payload_sha256": hashlib.sha256(bytes.fromhex(tag["payload_hex"])).hexdigest(),
                    "payload_hex": tag["payload_hex"],
                    "frame_index": tag["frame_index"],
                }
                for tag in sprite["tags"]
            ],
        },
        "frames": frames,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swf", type=Path, default=Path("game.swf"))
    parser.add_argument("--character-id", type=int, default=491)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    report = build_sprite_timeline_audit(args.swf.read_bytes(), args.character_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

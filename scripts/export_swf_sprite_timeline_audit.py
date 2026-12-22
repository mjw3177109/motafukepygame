"""Export a deterministic structural audit of one DefineSprite timeline.

This report records reducer snapshots and source tag provenance. It decodes the
bounded AVM1 ActionRecord subset used by Hero 491, but does not execute AVM1.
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
    label, separator, tail = payload.partition(b"\\x00")
    if not separator:
        raise ValueError("FrameLabel payload is not null-terminated")
    try:
        value = label.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("FrameLabel is not valid UTF-8") from exc
    return {"label": value, "trailing_bytes_hex": tail.hex()}


def _decode_avm1_action_records(payload: bytes) -> list[dict[str, Any]]:
    """Decode AVM1 ActionRecord boundaries and the ActionGotoFrame operand.

    AVM1 long actions (opcode >= 0x80) carry a little-endian UI16 payload
    length. ActionGotoFrame (0x81) carries a zero-based UI16 frame index.
    ActionEnd (0x00) terminates the stream. Unknown actions are preserved.
    """
    records: list[dict[str, Any]] = []
    offset = 0
    ended = False
    while offset < len(payload):
        start = offset
        opcode = payload[offset]
        offset += 1
        if opcode == 0:
            records.append({
                "opcode": opcode,
                "name": "ActionEnd",
                "source_offset": start,
                "payload_length": 0,
                "payload_hex": "",
            })
            ended = True
            if offset != len(payload):
                raise ValueError("bytes follow AVM1 ActionEnd")
            break

        if opcode >= 0x80:
            if offset + 2 > len(payload):
                raise ValueError("truncated AVM1 long-action length")
            length = int.from_bytes(payload[offset:offset + 2], "little")
            offset += 2
        else:
            length = 0
        end = offset + length
        if end > len(payload):
            raise ValueError("AVM1 ActionRecord payload exceeds DoAction boundary")
        data = payload[offset:end]
        record: dict[str, Any] = {
            "opcode": opcode,
            "name": "ActionGotoFrame" if opcode == 0x81 else f"Action_{opcode:02X}",
            "source_offset": start,
            "payload_length": length,
            "payload_hex": data.hex(),
        }
        if opcode == 0x81:
            if length != 2:
                raise ValueError("ActionGotoFrame payload must be exactly UI16")
            record["target_frame_index_zero_based"] = int.from_bytes(data, "little")
        records.append(record)
        offset = end

    if not ended:
        raise ValueError("AVM1 DoAction stream is missing ActionEnd")
    return records


def _decode_do_action(payload: bytes) -> dict[str, Any]:
    records = _decode_avm1_action_records(payload)
    return {
        "payload_hex": payload.hex(),
        "payload_length": len(payload),
        "semantic_decode": "bounded_avm1_action_record_decode",
        "records": records,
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
    do_action_records = []
    for tag in sprite["tags"]:
        payload = bytes.fromhex(tag["payload_hex"])
        if tag["code"] == 43:
            frame_labels.append({
                "source_frame_index": tag["frame_index"],
                "tag_offset_uncompressed": tag["offset"],
                **_decode_frame_label(payload),
            })
        elif tag["code"] == 12:
            do_action_records.append({
                "source_frame_index": tag["frame_index"],
                "tag_offset_uncompressed": tag["offset"],
                **_decode_do_action(payload),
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
            "Structural reducer snapshots plus bounded AVM1 ActionRecord decoding; "
            "AVM1 actions are not executed; no nested-sprite playback, renderer output, "
            "or visual equivalence is asserted."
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
        "do_action_records": do_action_records,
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
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

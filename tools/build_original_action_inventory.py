"""Build a source-addressable inventory of AVM1 action-bearing SWF tags.

Offsets are measured in the decompressed SWF body (after the 8-byte file
header), not in the compressed CWS byte stream. This is a structural index,
not an AVM1 interpreter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

ACTION_TAGS = {12: "DoAction", 59: "DoInitAction", 34: "DefineButton2"}


def _tag_stream(data: bytes, start: int, end: int, path: str, frame: int = 1, depth: int = 0):
    pos, current_frame = start, frame
    while pos < end:
        tag_start = pos
        if pos + 2 > end:
            raise ValueError(f"truncated tag header at {pos}")
        header = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        code, length = header >> 6, header & 63
        if length == 63:
            if pos + 4 > end:
                raise ValueError(f"truncated long tag header at {pos}")
            length = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        payload_start, payload_end = pos, pos + length
        if payload_end > end:
            raise ValueError(f"tag {code} exceeds container at {tag_start}")
        payload = data[payload_start:payload_end]
        if code in ACTION_TAGS:
            record = {
                "container": path,
                "frame": current_frame,
                "tag_code": code,
                "tag_name": ACTION_TAGS[code],
                "offset_space": "decompressed_swf_body",
                "tag_offset": tag_start,
                "payload_offset": payload_start,
                "payload_length": length,
                "payload_sha256": hashlib.sha256(payload).hexdigest(),
            }
            if code in (12, 59):
                record["payload_hex"] = payload.hex()
            yield record
        if code == 39:  # DefineSprite: ID + frame count + nested control tags
            if depth >= 64:
                raise ValueError("DefineSprite nesting exceeds 64")
            if length < 4:
                raise ValueError(f"truncated DefineSprite at {tag_start}")
            sprite_id, declared_frames = struct.unpack_from("<HH", payload, 0)
            yield from _tag_stream(
                data, payload_start + 4, payload_end,
                f"{path}/sprite:{sprite_id}", 1, depth + 1
            )
        pos = payload_end
        if code == 1:  # ShowFrame closes the current frame
            current_frame += 1
        if code == 0:
            break


def inventory(raw: bytes) -> dict:
    if len(raw) < 9 or raw[:3] not in (b"FWS", b"CWS"):
        raise ValueError("only FWS/CWS SWF is supported")
    declared = struct.unpack_from("<I", raw, 4)[0]
    body = raw[8:] if raw[:3] == b"FWS" else zlib.decompress(raw[8:])
    if len(body) + 8 != declared:
        raise ValueError("SWF declared length mismatch")
    rect_bits = body[0] >> 3
    if rect_bits == 0:
        raise ValueError("invalid SWF RECT bit width")
    header_end = (5 + 4 * rect_bits + 7) // 8 + 4
    if header_end > len(body):
        raise ValueError("truncated frame header")
    records = list(_tag_stream(body, header_end, len(body), "root"))
    return {
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "source_bytes": len(raw),
        "swf_version": raw[3],
        "offset_space": "decompressed_swf_body",
        "records": records,
        "record_count": len(records),
        "semantic_execution": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = inventory(args.swf.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"records={result['record_count']} sha256={result['source_sha256']}")


if __name__ == "__main__":
    main()

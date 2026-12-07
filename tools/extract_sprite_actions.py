"""Extract raw AVM1 DoAction records from a selected DefineSprite frame.

This is a structural extractor, not an ActionScript semantic interpreter.
Offsets are relative to the decompressed SWF body and are suitable for
reproducible evidence fixtures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path


def swf_body(raw: bytes) -> tuple[str, bytes]:
    if len(raw) < 8:
        raise ValueError("SWF header truncated")
    signature = raw[:3]
    if signature not in (b"FWS", b"CWS"):
        raise ValueError("only FWS/CWS are supported")
    declared = struct.unpack_from("<I", raw, 4)[0]
    body = raw[8:] if signature == b"FWS" else zlib.decompress(raw[8:])
    if len(body) + 8 != declared:
        raise ValueError("SWF declared length mismatch")
    return signature.decode("ascii"), body


def tag_records(data: bytes, base_offset: int = 0):
    """Yield (code, payload, tag_start, payload_start); reject truncation."""
    pos = 0
    while pos < len(data):
        if pos + 2 > len(data):
            raise ValueError("truncated tag header")
        start = pos
        info = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        code, length = info >> 6, info & 0x3f
        if length == 0x3f:
            if pos + 4 > len(data):
                raise ValueError("truncated long tag header")
            length = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        end = pos + length
        if end > len(data):
            raise ValueError("tag payload exceeds containing stream")
        yield code, data[pos:end], base_offset + start, base_offset + pos
        pos = end
        if code == 0:
            if pos != len(data):
                raise ValueError("bytes remain after nested End tag")
            return
    raise ValueError("tag stream has no End tag")


def find_sprite_frame_actions(body: bytes, sprite_id: int, frame_number: int) -> list[dict]:
    if not 1 <= frame_number:
        raise ValueError("frame_number is 1-based and must be positive")
    # Skip RECT and frame metadata in the top-level SWF body.
    nbits = body[0] >> 3
    rect_bytes = (5 + 4 * nbits + 7) // 8
    top_start = rect_bytes + 4
    if top_start > len(body):
        raise ValueError("truncated SWF frame header")
    found = []
    for code, payload, tag_offset, payload_offset in tag_records(body[top_start:], top_start):
        if code != 39:
            continue
        if len(payload) < 4:
            raise ValueError("DefineSprite header truncated")
        character_id, declared_frames = struct.unpack_from("<HH", payload)
        if character_id != sprite_id:
            continue
        if frame_number > declared_frames:
            raise ValueError(f"sprite {sprite_id} declares only {declared_frames} frames")
        current_frame = 1
        nested = payload[4:]
        nested_base = payload_offset + 4
        for inner_code, inner_payload, inner_tag_offset, inner_payload_offset in tag_records(nested, nested_base):
            if inner_code == 12 and current_frame == frame_number:
                found.append({
                    "sprite_id": sprite_id,
                    "declared_frame_count": declared_frames,
                    "frame_number": current_frame,
                    "tag_code": inner_code,
                    "tag_body_offset": inner_tag_offset,
                    "payload_body_offset": inner_payload_offset,
                    "payload_length": len(inner_payload),
                    "action_sha256": hashlib.sha256(inner_payload).hexdigest(),
                    "action_hex": inner_payload.hex(),
                })
            if inner_code == 1:
                current_frame += 1
            if inner_code == 0:
                break
        if not found:
            raise ValueError(f"no DoAction tag found in sprite {sprite_id} frame {frame_number}")
        return found
    raise ValueError(f"DefineSprite {sprite_id} not found")


def extract(raw: bytes, sprite_id: int, frame_number: int) -> dict:
    signature, body = swf_body(raw)
    actions = find_sprite_frame_actions(body, sprite_id, frame_number)
    return {
        "signature": signature,
        "swf_sha256": hashlib.sha256(raw).hexdigest(),
        "sprite_id": sprite_id,
        "frame_number": frame_number,
        "semantic_interpretation": False,
        "actions": actions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swf", type=Path)
    parser.add_argument("--sprite-id", type=int, required=True)
    parser.add_argument("--frame", type=int, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = extract(args.swf.read_bytes(), args.sprite_id, args.frame)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()

"""Decode raw DefineButton2 ButtonCondAction byte ranges without FFDec decompilation.

This is a structural parser only: it preserves exact ActionRecord bytes and does not
claim to interpret ActionScript control flow or prove gameplay parity.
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


def iter_tags(body: bytes):
    if not body:
        raise ValueError("empty SWF body")
    nbits = body[0] >> 3
    if not 1 <= nbits <= 31:
        raise ValueError("invalid RECT width")
    rect_bytes = (5 + 4 * nbits + 7) // 8
    offset = rect_bytes + 4
    if offset > len(body):
        raise ValueError("truncated frame header")
    while offset + 2 <= len(body):
        tag_start = offset
        info = struct.unpack_from("<H", body, offset)[0]
        offset += 2
        tag_code, length = info >> 6, info & 0x3F
        if length == 0x3F:
            if offset + 4 > len(body):
                raise ValueError("truncated long tag header")
            length = struct.unpack_from("<I", body, offset)[0]
            offset += 4
        end = offset + length
        if end > len(body):
            raise ValueError("tag payload exceeds SWF body")
        yield tag_code, body[offset:end], tag_start
        offset = end
        if tag_code == 0:
            return
    raise ValueError("missing End tag")


def decode_action_records(data: bytes) -> list[dict]:
    """Decode ActionRecord boundaries and resolve ActionJump/ActionIf targets.

    Branch offsets are signed little-endian SI16 values relative to the byte
    immediately following the branch ActionRecord (SWF AVM1 rule).
    """
    records, offset = [], 0
    while offset < len(data):
        start = offset
        opcode = data[offset]
        offset += 1
        if opcode == 0:
            records.append({"offset": start, "opcode": 0, "length": 1,
                            "name": "End"})
            if offset != len(data):
                raise ValueError("bytes remain after ActionEnd")
            break
        payload = b""
        if opcode >= 0x80:
            if offset + 2 > len(data):
                raise ValueError("truncated long ActionRecord length")
            size = struct.unpack_from("<H", data, offset)[0]
            offset += 2
            if offset + size > len(data):
                raise ValueError("ActionRecord payload exceeds condition block")
            payload = data[offset:offset + size]
            offset += size
        record = {"offset": start, "opcode": opcode, "length": offset - start}
        if opcode in (0x99, 0x9D):  # ActionJump / ActionIf
            if len(payload) != 2:
                raise ValueError("ActionJump/ActionIf must have a 2-byte SI16 offset")
            displacement = struct.unpack("<h", payload)[0]
            target = offset + displacement
            record.update({
                "name": "ActionJump" if opcode == 0x99 else "ActionIf",
                "branch_displacement": displacement,
                "branch_target_offset": target,
            })
        records.append(record)
    else:
        raise ValueError("ActionRecord sequence has no End opcode")

    # Resolve targets only after all instruction boundaries are known.
    boundary_to_index = {record["offset"]: i for i, record in enumerate(records)}
    for record in records:
        if "branch_target_offset" in record:
            target = record["branch_target_offset"]
            if target not in boundary_to_index:
                raise ValueError(
                    f"branch target {target} is not an ActionRecord boundary"
                )
            record["branch_target_record_index"] = boundary_to_index[target]
    return records
def decode_button_condition_flags(flags: int) -> dict:
    """Decode BUTTONCONDACTION condition bits as specified by SWF."""
    if not isinstance(flags, int) or isinstance(flags, bool) or not 0 <= flags <= 0xFFFF:
        raise ValueError("condition flags must be an unsigned 16-bit integer")
    # BUTTONCONDACTION is a packed bitfield, not a host-endian UI16
    # bit-numbering scheme. In the serialized little-endian word, the first
    # condition byte is flags[7:0] (mouse transitions); the second byte holds
    # CondKeyPress in flags[15:9] and CondOverDownToIdle in flags[8].
    # This layout is cross-checked against FFDec's real button 856 Up/Down
    # exports (raw flags 0x1C00/0x1E00) and button 718 key "2" (0x6400).
    transition_bits = {
        "idle_to_over_down": 7, "out_down_to_idle": 6,
        "out_down_to_over_down": 5, "over_down_to_out_down": 4,
        "over_down_to_over_up": 3, "over_up_to_over_down": 2,
        "over_up_to_idle": 1, "idle_to_over_up": 0,
        "over_down_to_idle": 8,
    }
    key_code = (flags >> 9) & 0x7F
    key_names = {1: "left", 2: "right", 3: "home", 4: "end", 5: "insert",
                 6: "delete", 8: "backspace", 13: "enter", 14: "up",
                 15: "down", 16: "page_up", 17: "page_down", 18: "tab", 19: "escape"}
    if key_code == 0:
        key_event_semantics = "no-key"
    elif key_code in key_names:
        key_event_semantics = "special-key-code"
    elif 32 <= key_code <= 126:
        # SWF specifies these as composite character events: Shift changes
        # the trapped character. They are not raw physical-key identifiers.
        key_event_semantics = "shift-composite-character"
    else:
        key_event_semantics = "unmapped-key-code"
    return {
        "raw": flags,
        "key_code": key_code,
        "key_name": key_names.get(key_code, chr(key_code) if 32 <= key_code <= 126 else None),
        "key_event_semantics": key_event_semantics,
        "transitions": {name: bool(flags & (1 << bit)) for name, bit in transition_bits.items()},
    }

def decode_define_button2(payload: bytes) -> dict:
    if len(payload) < 6:
        raise ValueError("DefineButton2 payload too short")
    character_id, = struct.unpack_from("<H", payload, 0)
    action_offset, = struct.unpack_from("<H", payload, 3)
    result = {"character_id": character_id, "action_offset": action_offset,
              "conditions": []}
    if action_offset == 0:
        return result

    # SWF spec: ActionOffset is measured from the start of the ActionOffset
    # UI16 field (payload offset 3), not from the end of that field.
    first = 3 + action_offset
    if first < 6 or first + 4 > len(payload):
        raise ValueError("ActionOffset points outside DefineButton2 payload")
    cursor = first
    while True:
        if cursor + 4 > len(payload):
            raise ValueError("truncated ButtonCondAction header")
        block_start = cursor
        block_size, condition = struct.unpack_from("<HH", payload, cursor)
        cursor += 4
        if block_size:
            block_end = block_start + block_size
            if block_end <= cursor or block_end > len(payload):
                raise ValueError("invalid ButtonCondAction size")
            action_bytes = payload[cursor:block_end]
            cursor = block_end
        else:
            block_end = len(payload)
            action_bytes = payload[cursor:block_end]
        records = decode_action_records(action_bytes)
        result["conditions"].append({
            "condition_flags": condition,
            "decoded_condition": decode_button_condition_flags(condition),
            "block_offset": block_start,
            "block_size": block_size,
            "action_bytes": len(action_bytes),
            "action_sha256": hashlib.sha256(action_bytes).hexdigest(),
            "action_hex": action_bytes.hex(),
            "records": records,
        })
        if block_size == 0:
            break
    return result


def extract(raw: bytes) -> dict:
    signature, body = swf_body(raw)
    buttons = []
    for tag_code, payload, body_offset in iter_tags(body):
        if tag_code == 34:
            item = decode_define_button2(payload)
            item["tag_body_offset"] = body_offset
            item["payload_sha256"] = hashlib.sha256(payload).hexdigest()
            buttons.append(item)
    return {"signature": signature, "swf_sha256": hashlib.sha256(raw).hexdigest(),
            "define_button2_count": len(buttons), "buttons": buttons,
            "semantic_interpretation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swf", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = extract(args.swf.read_bytes())
    output = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + chr(10), encoding="utf-8")
    print(output, end="")


if __name__ == "__main__":
    main()

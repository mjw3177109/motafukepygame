"""Build a structural basic-block CFG for a bounded AVM1 function body.

This is deliberately not an AVM1 interpreter: operands are opaque except for
the signed relative displacement in ActionJump and ActionIf.
"""
from __future__ import annotations

import struct
from typing import Any

JUMP = 0x99
IF = 0x9D
END = 0x00
RETURN = 0x3E
THROW = 0x2A


def decode_records(code: bytes) -> list[dict[str, Any]]:
    records = []
    pos = 0
    while pos < len(code):
        start = pos
        opcode = code[pos]
        pos += 1
        length = 0
        if opcode >= 0x80:
            if pos + 2 > len(code):
                raise ValueError(f"truncated action header at {start}")
            length = struct.unpack_from("<H", code, pos)[0]
            pos += 2
        end = pos + length
        if end > len(code):
            raise ValueError(f"action payload exceeds function at {start}")
        row = {"offset": start, "opcode": opcode, "length": length,
               "operand_start": pos, "end": end}
        if opcode in (JUMP, IF):
            if length != 2:
                raise ValueError(f"branch at {start} must have 2-byte displacement")
            displacement = struct.unpack_from("<h", code, pos)[0]
            target = end + displacement
            row.update(displacement=displacement, target=target)
        records.append(row)
        pos = end
        if opcode == END:
            if pos != len(code):
                raise ValueError("bytes remain after End action")
            break
    if pos != len(code):
        raise ValueError("function body did not end on an ActionRecord boundary")
    return records


def build_cfg(code: bytes) -> dict[str, Any]:
    """Return instruction-level records and basic blocks with structural edges."""
    records = decode_records(code)
    if not records:
        raise ValueError("empty AVM1 function body")
    by_offset = {row["offset"]: row for row in records}
    size = len(code)
    for row in records:
        if row["opcode"] in (JUMP, IF):
            target = row["target"]
            if target not in by_offset and target != size:
                raise ValueError(f"branch at {row['offset']} targets non-boundary {target}")

    leaders = {records[0]["offset"]}
    for row in records:
        if row["opcode"] in (JUMP, IF):
            if row["target"] < size:
                leaders.add(row["target"])
            if row["end"] < size:
                leaders.add(row["end"])
    ordered = sorted(leaders)
    blocks = []
    offset_to_block = {}
    for index, start in enumerate(ordered):
        end = ordered[index + 1] if index + 1 < len(ordered) else size
        members = [row for row in records if start <= row["offset"] < end]
        if not members or members[0]["offset"] != start:
            raise ValueError(f"leader {start} is not an instruction boundary")
        block_id = f"b{index:03d}"
        blocks.append({"id": block_id, "start": start, "end": end,
                       "instruction_offsets": [r["offset"] for r in members]})
        for row in members:
            offset_to_block[row["offset"]] = block_id

    block_by_start = {b["start"]: b for b in blocks}
    for block in blocks:
        last = by_offset[block["instruction_offsets"][-1]]
        successors = []
        op = last["opcode"]
        if op == JUMP:
            if last["target"] < size:
                successors.append({"kind": "jump", "to": offset_to_block[last["target"]]})
        elif op == IF:
            if last["target"] < size:
                successors.append({"kind": "if_true", "to": offset_to_block[last["target"]]})
            if last["end"] < size:
                successors.append({"kind": "if_false", "to": offset_to_block[last["end"]]})
        elif op not in (END, RETURN, THROW) and last["end"] < size:
            successors.append({"kind": "fallthrough", "to": offset_to_block[last["end"]]})
        block["successors"] = successors

    return {
        "code_size": size,
        "instruction_count": len(records),
        "branch_count": sum(r["opcode"] in (JUMP, IF) for r in records),
        "block_count": len(blocks),
        "blocks": blocks,
        "instructions": records,
        "semantic_execution": False,
        "gameplay_parity_verified": False,
    }

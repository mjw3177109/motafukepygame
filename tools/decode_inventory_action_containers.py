"""Decode DoInitAction records already present in a SWF action inventory.

This joins the source-addressable SWF Tag inventory to the strict container
parser. It preserves source tag offsets and keeps nested action offsets in
their own coordinate space. It does not execute AVM1 or infer game semantics.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.parse_swf_action_containers import parse_do_init_action


def decode_inventory(source: dict) -> dict:
    if not isinstance(source, dict) or not isinstance(source.get("records"), list):
        raise ValueError("inventory must contain a records list")
    decoded = []
    for record in source["records"]:
        if record.get("tag_name") != "DoInitAction":
            continue
        payload_hex = record.get("payload_hex")
        if not isinstance(payload_hex, str):
            raise ValueError("DoInitAction inventory record is missing payload_hex")
        try:
            payload = bytes.fromhex(payload_hex)
        except ValueError as exc:
            raise ValueError("invalid DoInitAction payload_hex") from exc
        parsed = parse_do_init_action(payload)
        decoded.append({
            "source": {
                "container": record.get("container"),
                "frame": record.get("frame"),
                "tag_offset": record.get("tag_offset"),
                "payload_offset": record.get("payload_offset"),
                "payload_length": record.get("payload_length"),
                "payload_sha256": record.get("payload_sha256"),
                "offset_space": record.get("offset_space"),
            },
            "parsed": parsed,
        })
    return {
        "source_sha256": source.get("source_sha256"),
        "source_offset_space": source.get("offset_space"),
        "decoded_count": len(decoded),
        "semantic_execution": False,
        "records": decoded,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = decode_inventory(json.loads(args.inventory.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"decoded_doinitaction={result['decoded_count']} source_sha256={result['source_sha256']}")


if __name__ == "__main__":
    main()

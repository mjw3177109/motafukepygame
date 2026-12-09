"""Lossless parser for the SWF DoInitAction tag payload.

DoInitAction begins with a UI16 SpriteId followed by an AVM1 action list.
Offsets returned here are relative to the DoInitAction tag payload; nested
ActionRecord offsets remain relative to the action-list bytes.
"""
from __future__ import annotations

import hashlib
import struct

from tools.parse_avm1_action_records import parse_action_records


def parse_do_init_action(payload: bytes) -> dict:
    """Separate the SpriteId prefix from the bounded AVM1 action stream."""
    if not isinstance(payload, bytes):
        raise TypeError("DoInitAction payload must be bytes")
    if len(payload) < 3:
        raise ValueError("DoInitAction payload must contain SpriteId and ActionEnd")

    sprite_id = struct.unpack_from("<H", payload, 0)[0]
    action_bytes = payload[2:]
    records = parse_action_records(action_bytes)
    return {
        "tag": "DoInitAction",
        "sprite_id": sprite_id,
        "sprite_id_offset": 0,
        "action_stream_offset": 2,
        "action_stream_length": len(action_bytes),
        "action_stream_sha256": hashlib.sha256(action_bytes).hexdigest(),
        "action_stream_hex": action_bytes.hex(),
        "actions": records,
        "offset_spaces": {
            "container_fields": "do_init_action_tag_payload",
            "actions": "action_stream",
        },
    }

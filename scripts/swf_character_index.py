"""Source-offset-preserving CharacterID index for bounded SWF tag streams.

This indexes supported definition tags and PlaceObject2 references. Other
placement tags are returned as source-located unsupported records; this module
does not rasterize shapes, decode bitmap payloads, or execute AVM1.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from scripts.swf_definesprite import decode_place_object2
from scripts.swf_place_object import decode_place_object


DEFINITION_TAGS = {
    2: "DefineShape", 6: "DefineBits", 7: "DefineButton",
    10: "DefineFont", 11: "DefineText", 14: "DefineSound",
    20: "DefineBitsLossless", 21: "DefineBitsJPEG2",
    22: "DefineShape2", 32: "DefineShape3", 33: "DefineText2",
    34: "DefineButton2", 35: "DefineBitsJPEG3",
    36: "DefineBitsLossless2", 37: "DefineEditText",
    39: "DefineSprite", 46: "DefineMorphShape",
    48: "DefineFont2", 60: "DefineVideoStream", 75: "DefineFont3",
    83: "DefineShape4", 84: "DefineMorphShape2", 87: "DefineBinaryData",
    90: "DefineBitsJPEG4", 91: "DefineFont4",
}

UNSUPPORTED_PLACEMENT_TAGS = {
    70: "PlaceObject3",
}


class CharacterIndexError(ValueError):
    """Malformed or ambiguous CharacterID resource graph."""


def build_character_index(parsed: dict[str, Any]) -> dict[str, Any]:
    """Index definitions and PlaceObject2 uses; locate unsupported placements."""
    groups: list[tuple[tuple[int, ...], list[dict[str, Any]]]] = [
        ((), parsed.get("top_level_tags", []))
    ]
    groups.extend(
        (tuple(sprite["path"]), sprite["tags"])
        for sprite in parsed.get("sprites", [])
    )

    definitions: dict[int, list[dict[str, Any]]] = defaultdict(list)
    references: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []
    for timeline_path, tags in groups:
        for tag in tags:
            code = tag.get("code")
            if code in DEFINITION_TAGS:
                payload = bytes.fromhex(tag.get("payload_hex", ""))
                if len(payload) < 2:
                    raise CharacterIndexError(
                        f"{DEFINITION_TAGS[code]} at {tag.get('offset')} has no CharacterID"
                    )
                character_id = int.from_bytes(payload[:2], "little")
                if character_id == 0:
                    raise CharacterIndexError(
                        f"{DEFINITION_TAGS[code]} at {tag.get('offset')} uses CharacterID 0"
                    )
                definitions[character_id].append({
                    "character_id": character_id,
                    "tag_code": code,
                    "tag_name": DEFINITION_TAGS[code],
                    "source_offset": tag.get("offset"),
                    "payload_offset": tag.get("payload_offset"),
                    "payload_length": tag.get("length"),
                    "timeline_path": list(timeline_path),
                })
            elif code == 4:
                item = decode_place_object(bytes.fromhex(tag.get("payload_hex", "")))
                references.append({
                    "character_id": item["character_id"],
                    "depth": item["depth"],
                    "tag_code": 4,
                    "matrix": item["matrix"],
                    "source_offset": tag.get("offset"),
                    "payload_offset": tag.get("payload_offset"),
                    "payload_length": tag.get("length"),
                    "timeline_path": list(timeline_path),
                })
            elif code == 26:
                item = decode_place_object2(bytes.fromhex(tag.get("payload_hex", "")))
                if item["has_character"]:
                    references.append({
                        "character_id": item["character_id"],
                        "depth": item["depth"],
                        "tag_code": 26,
                        "source_offset": tag.get("offset"),
                        "payload_offset": tag.get("payload_offset"),
                        "payload_length": tag.get("length"),
                        "timeline_path": list(timeline_path),
                    })
            elif code in UNSUPPORTED_PLACEMENT_TAGS:
                unsupported.append({
                    "tag_code": code,
                    "tag_name": UNSUPPORTED_PLACEMENT_TAGS[code],
                    "source_offset": tag.get("offset"),
                    "payload_offset": tag.get("payload_offset"),
                    "payload_length": tag.get("length"),
                    "timeline_path": list(timeline_path),
                })

    duplicates = {
        character_id: entries
        for character_id, entries in definitions.items()
        if len(entries) != 1
    }
    if duplicates:
        ids = ", ".join(str(value) for value in sorted(duplicates))
        raise CharacterIndexError(f"duplicate CharacterID definitions: {ids}")

    definition_ids = set(definitions)
    unresolved = [
        ref for ref in references if ref["character_id"] not in definition_ids
    ]
    return {
        "definition_count": len(definitions),
        "reference_count": len(references),
        "definitions": {
            str(key): entries[0] for key, entries in sorted(definitions.items())
        },
        "references": references,
        "unresolved_references": unresolved,
        "unsupported_placement_tags": unsupported,
    }

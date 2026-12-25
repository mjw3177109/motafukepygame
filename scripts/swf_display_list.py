"""Bounded SWF display-list reducer for PlaceObject2/RemoveObject/ShowFrame.

This is a deterministic structural reducer, not a Flash renderer or AVM1 VM.
Unsupported PlaceObject2 ClipActions are rejected rather than guessed.
"""
from __future__ import annotations

import copy
import struct
from typing import Any

from scripts.swf_definesprite import (
    SwfFormatError,
    _read_u16,
    decode_cxformwithalpha,
    decode_matrix,
)
from scripts.swf_remove_object import decode_remove_object, RemoveObjectFormatError
from scripts.swf_clip_actions import parse_clip_actions, ClipActionsFormatError


class DisplayListError(ValueError):
    """Invalid or unsupported display-list transition."""


def decode_place_object2_full(payload: bytes, *, swf_version: int = 10) -> dict[str, Any]:
    if len(payload) < 3:
        raise DisplayListError("PlaceObject2 payload is shorter than flags and depth")
    flags = payload[0]
    depth = _read_u16(payload, 1)
    if depth == 0:
        raise DisplayListError("PlaceObject2 Depth must be non-zero")
    cursor = 3
    result: dict[str, Any] = {
        "depth": depth,
        "move": bool(flags & 0x01),
        "has_character": bool(flags & 0x02),
        "has_matrix": bool(flags & 0x04),
        "has_color_transform": bool(flags & 0x08),
        "has_ratio": bool(flags & 0x10),
        "has_name": bool(flags & 0x20),
        "has_clip_depth": bool(flags & 0x40),
        "has_clip_actions": bool(flags & 0x80),
    }
    if result["has_character"]:
        result["character_id"] = _read_u16(payload, cursor)
        if result["character_id"] == 0:
            raise DisplayListError("PlaceObject2 CharacterID must be non-zero")
        cursor += 2
    if result["has_matrix"]:
        try:
            matrix = decode_matrix(payload[cursor:])
        except SwfFormatError as exc:
            raise DisplayListError(str(exc)) from exc
        result["matrix"] = matrix
        cursor += matrix["bytes_consumed"]
    if result["has_color_transform"]:
        try:
            color = decode_cxformwithalpha(payload[cursor:])
        except SwfFormatError as exc:
            raise DisplayListError(str(exc)) from exc
        result["color_transform"] = color
        cursor += color["bytes_consumed"]
    if result["has_ratio"]:
        result["ratio"] = _read_u16(payload, cursor)
        cursor += 2
    if result["has_name"]:
        end = payload.find(b"\x00", cursor)
        if end < 0:
            raise DisplayListError("PlaceObject2 Name is not null-terminated")
        try:
            result["name"] = payload[cursor:end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DisplayListError("PlaceObject2 Name is not valid UTF-8") from exc
        cursor = end + 1
    if result["has_clip_depth"]:
        result["clip_depth"] = _read_u16(payload, cursor)
        cursor += 2
        if result["clip_depth"] <= depth:
            raise DisplayListError("ClipDepth must be greater than Depth")
    if result["has_clip_actions"]:
        try:
            result["clip_actions"] = parse_clip_actions(
                payload[cursor:], swf_version=swf_version
            )
        except ClipActionsFormatError as exc:
            raise DisplayListError(f"invalid PlaceObject2 ClipActions: {exc}") from exc
        cursor += result["clip_actions"]["bytes_consumed"]
    if cursor != len(payload):
        raise DisplayListError("unexpected trailing PlaceObject2 payload bytes")
    if not result["move"] and not result["has_character"]:
        raise DisplayListError("PlaceObject2 without Move or Character is invalid")
    result["bytes_consumed"] = cursor
    return result


class DisplayList:
    """Applies the supported display-list tags and captures ShowFrame snapshots."""

    def __init__(self, *, swf_version: int = 10) -> None:
        if not isinstance(swf_version, int) or swf_version < 1:
            raise DisplayListError("SWF version must be a positive integer")
        self.swf_version = swf_version
        self.objects: dict[int, dict[str, Any]] = {}
        self.snapshots: list[dict[int, dict[str, Any]]] = []

    def _place(self, item: dict[str, Any]) -> None:
        depth = item["depth"]
        current = self.objects.get(depth)
        if item["move"] and current is None:
            raise DisplayListError(f"Move references empty Depth {depth}")
        if item["has_character"]:
            updated = {"character_id": item["character_id"]}
            if item["move"] and current is not None:
                updated.update(copy.deepcopy(current))
                updated["character_id"] = item["character_id"]
        else:
            updated = copy.deepcopy(current)
        for key in ("matrix", "color_transform", "ratio", "name", "clip_depth", "clip_actions"):
            if key in item:
                updated[key] = copy.deepcopy(item[key])
        self.objects[depth] = updated

    def apply_tag(self, tag: dict[str, Any]) -> None:
        code = tag.get("code")
        try:
            payload = bytes.fromhex(tag.get("payload_hex", ""))
        except ValueError as exc:
            raise DisplayListError("tag payload_hex is malformed") from exc
        if code == 26:
            self._place(decode_place_object2_full(payload, swf_version=self.swf_version))
        elif code == 5:
            try:
                item = decode_remove_object(payload)
            except RemoveObjectFormatError as exc:
                raise DisplayListError(str(exc)) from exc
            depth = item["depth"]
            current = self.objects.get(depth)
            if current is None or current.get("character_id") != item["character_id"]:
                raise DisplayListError("RemoveObject CharacterID/Depth does not match display list")
            del self.objects[depth]
        elif code == 28:
            if len(payload) != 2:
                raise DisplayListError("RemoveObject2 payload must be exactly two bytes")
            depth = struct.unpack("<H", payload)[0]
            if depth == 0 or depth not in self.objects:
                raise DisplayListError("RemoveObject2 references invalid or empty Depth")
            del self.objects[depth]
        elif code == 1:
            if payload:
                raise DisplayListError("ShowFrame must have an empty payload")
            self.snapshots.append(copy.deepcopy(self.objects))
        elif code in (4, 70):
            tag_name = "PlaceObject" if code == 4 else "PlaceObject3"
            raise DisplayListError(f"{tag_name} is not supported by this reducer")

    def apply_tags(self, tags: list[dict[str, Any]]) -> list[dict[int, dict[str, Any]]]:
        for tag in tags:
            self.apply_tag(tag)
        return copy.deepcopy(self.snapshots)

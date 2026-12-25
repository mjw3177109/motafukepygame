"""Resolve SWF CharacterIDs to provenance-tracked FFDec SVG exports.

Expected export layout: <asset_root>/<CharacterID>.svg. This module only resolves
and verifies source bytes; rasterization remains in swf_svg_asset_renderer.
"""
from __future__ import annotations

import hashlib
from pathlib import Path


def load_character_svg(
    asset_root: str | Path,
    character_id: int,
    *,
    expected_sha256: str | None = None,
) -> bytes:
    """Load one extracted SVG by SWF CharacterID, failing closed on bad paths/data."""
    if isinstance(character_id, bool) or not isinstance(character_id, int):
        raise ValueError("character_id must be an integer")
    if not 1 <= character_id <= 65535:
        raise ValueError("character_id must be in [1, 65535]")
    if expected_sha256 is not None:
        if (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_sha256)
        ):
            raise ValueError("expected_sha256 must be a lowercase SHA-256 hex digest")

    root = Path(asset_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("asset_root must be a directory")
    candidate = (root / f"{character_id}.svg").resolve(strict=True)
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError("resolved asset escapes asset_root") from exc
    if not candidate.is_file():
        raise ValueError("CharacterID asset must be a regular file")

    data = candidate.read_bytes()
    if not data:
        raise ValueError("CharacterID SVG asset is empty")
    digest = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError("CharacterID SVG SHA-256 does not match pinned provenance")
    return data

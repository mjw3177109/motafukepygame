#!/usr/bin/env python3
"""Build a provenance-only index of FFDec-exported Sprite frame PNGs."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import zipfile
from collections import defaultdict
from pathlib import Path

SPRITE_RE = re.compile(r"^resources/sprites/DefineSprite_(?P<id>\\d+)_(?P<alias>mt_[^/]+)/(?P<frame>\\d+)\\.png$")


def _png_dimensions(data: bytes, path: str) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\\x89PNG\\r\\n\\x1a\\n" or data[12:16] != b"IHDR":
        raise ValueError(f"not a valid PNG header: {path}")
    return struct.unpack(">II", data[16:24])


def build_inventory(source_path: str, *, run_id: int | None = None, artifact_id: int | None = None, artifact_sha256: str | None = None) -> dict:
    """Build from either a staged artifact directory or a downloaded artifact ZIP."""
    root = Path(source_path)
    archive = None
    if root.is_dir():
        names = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
        read_bytes = lambda name: (root / name).read_bytes()
    else:
        archive = zipfile.ZipFile(source_path)
        names = sorted(n for n in archive.namelist() if not n.endswith("/"))
        read_bytes = archive.read

    source_text = read_bytes("source-sha256.txt").decode("utf-8")
    source_hashes = {}
    for line in source_text.splitlines():
        digest, _, filename = line.partition("  ")
        if digest and filename:
            source_hashes[filename] = digest

    groups: dict[tuple[int, str], list[tuple[int, str]]] = defaultdict(list)
    for name in names:
        match = SPRITE_RE.match(name)
        if match:
            groups[(int(match.group("id")), match.group("alias"))].append((int(match.group("frame")), name))

    sprites = []
    for (character_id, alias), entries in sorted(groups.items(), key=lambda x: (x[0][0], x[0][1])):
        frames = []
        seen = set()
        image_groups: dict[str, list[int]] = defaultdict(list)
        for frame_number, path in sorted(entries):
            if frame_number in seen:
                raise ValueError(f"duplicate frame {frame_number} for {alias}")
            seen.add(frame_number)
            data = read_bytes(path)
            width, height = _png_dimensions(data, path)
            digest = hashlib.sha256(data).hexdigest()
            frames.append({"frame": frame_number, "path": path, "sha256": digest, "width": width, "height": height})
            image_groups[digest].append(frame_number)
        sprites.append({
            "character_id": character_id,
            "alias": alias,
            "frame_count": len(frames),
            "unique_frame_image_count": len(image_groups),
            "frame_image_groups": [
                {"sha256": digest, "frames": frame_numbers}
                for digest, frame_numbers in sorted(image_groups.items())
            ],
            "frame_numbers": [item["frame"] for item in frames],
            "frames": frames,
            "runtime_binding_approved": False,
            "visual_parity_verified": False,
        })

    aliases = {item["alias"] for item in sprites}
    numeric = sorted((a for a in aliases if re.fullmatch(r"mt_\\d+", a)), key=lambda a: int(a[3:]))
    non_numeric = sorted(aliases - set(numeric))
    if archive is not None:
        archive.close()
    return {
        "schema_version": 1,
        "source": {
            "swf_sha256": source_hashes.get("game.swf"),
            "ffdec_sha256": source_hashes.get("FFDec/ffdec.jar"),
            "artifact_source": Path(source_path).name,
            "workflow_run_id": run_id,
            "artifact_id": artifact_id,
            "artifact_zip_sha256": artifact_sha256,
        },
        "scope": "FFDec-exported Sprite frame inventory with exact-image duplicate groups; no playback timing, Tile mapping, or visual approval.",
        "sprite_directory_count": len(sprites),
        "numeric_mt_alias_count": len(numeric),
        "non_numeric_mt_alias_count": len(non_numeric),
        "numeric_mt_aliases": numeric,
        "non_numeric_mt_aliases": non_numeric,
        "sprites": sprites,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact_source", help="staged artifact directory or downloaded artifact ZIP")
    parser.add_argument("output_json")
    parser.add_argument("--run-id", type=int)
    parser.add_argument("--artifact-id", type=int)
    parser.add_argument("--artifact-sha256")
    args = parser.parse_args()
    inventory = build_inventory(args.artifact_source, run_id=args.run_id, artifact_id=args.artifact_id, artifact_sha256=args.artifact_sha256)
    with open(args.output_json, "w", encoding="utf-8", newline="\\n") as handle:
        json.dump(inventory, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\\n")
    print(
        f"Indexed {inventory['sprite_directory_count']} Sprite directories; "
        f"{inventory['numeric_mt_alias_count']} numeric mt_* aliases; "
        f"{inventory['non_numeric_mt_alias_count']} non-numeric mt_* aliases"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

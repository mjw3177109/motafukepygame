"""Verify real FFDec-exported Hero 491 PNGs against the pinned source manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path


def _read_source_hashes(root: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for line in (root / "source-sha256.txt").read_text(encoding="utf-8").splitlines():
        digest, separator, filename = line.partition("  ")
        if separator and digest and filename:
            hashes[filename] = digest
    return hashes


def _png_dimensions(data: bytes, path: str) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"invalid PNG header: {path}")
    return struct.unpack(">II", data[16:24])


def verify_hero_491_artifact(root: Path, manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    provenance = manifest["provenance"]
    sprite = manifest["sprite"]
    expected_dir = f"resources/sprites/DefineSprite_{sprite['character_id']}_{sprite['alias']}"
    source_hashes = _read_source_hashes(root)

    expected_sources = {
        "game.swf": provenance["source_sha256"],
        provenance["ffdec_jar_path"]: provenance["ffdec_jar_sha256"],
    }
    for name, expected in expected_sources.items():
        actual = source_hashes.get(name)
        if actual != expected:
            raise ValueError(f"source fingerprint mismatch for {name}: {actual!r}")

    expected_frames: dict[int, str] = {}
    for run in manifest["identical_frame_runs"]:
        digest = run["sha256"]
        if len(digest) != 64:
            raise ValueError("manifest contains malformed frame SHA-256")
        for frame in range(run["start"], run["end"] + 1):
            if frame in expected_frames:
                raise ValueError(f"overlapping manifest frame {frame}")
            expected_frames[frame] = digest

    frame_paths = list((root / expected_dir).glob("*.png"))
    if any(not path.stem.isdigit() for path in frame_paths):
        raise ValueError("Hero frame inventory contains a non-numeric PNG filename")
    frame_paths.sort(key=lambda path: int(path.stem))
    actual_numbers = []
    verified_bytes = 0
    for path in frame_paths:
        try:
            number = int(path.stem)
        except ValueError as exc:
            raise ValueError(f"non-numeric Hero frame filename: {path.name}") from exc
        actual_numbers.append(number)
        data = path.read_bytes()
        width, height = _png_dimensions(data, path.as_posix())
        if (width, height) != (sprite["frame_width_px"], sprite["frame_height_px"]):
            raise ValueError(f"unexpected dimensions for frame {number}: {width}x{height}")
        actual_hash = hashlib.sha256(data).hexdigest()
        if expected_frames.get(number) != actual_hash:
            raise ValueError(f"frame SHA-256 mismatch for Hero 491 frame {number}")
        verified_bytes += len(data)

    expected_numbers = list(range(1, sprite["frame_count"] + 1))
    if actual_numbers != expected_numbers:
        raise ValueError(f"Hero frame inventory mismatch: expected 1..{len(expected_numbers)}, got {actual_numbers}")
    if set(expected_frames) != set(expected_numbers):
        raise ValueError("manifest frame runs do not cover exactly the declared Hero frame range")

    return {
        "character_id": sprite["character_id"],
        "verified_png_count": len(frame_paths),
        "verified_frame_bytes": verified_bytes,
        "verified_frame_runs": len(manifest["identical_frame_runs"]),
        "source_fingerprints": "matched",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_directory", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    result = verify_hero_491_artifact(args.artifact_directory, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

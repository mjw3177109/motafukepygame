#!/usr/bin/env python3
"""Stage FFDec exports without losing case-distinct paths in GitHub artifacts."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path


def normalize_tree(source: Path, destination: Path) -> dict[str, str]:
    if not source.is_dir():
        raise FileNotFoundError(source)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    files = sorted(p for p in source.rglob("*") if p.is_file())
    groups: dict[str, list[Path]] = defaultdict(list)
    for path in files:
        groups[path.relative_to(source).as_posix().casefold()].append(path)

    mapping: dict[str, str] = {}
    used: set[str] = set()
    for path in files:
        relative = path.relative_to(source)
        original = relative.as_posix()
        target_relative = relative
        if len(groups[original.casefold()]) > 1:
            digest = hashlib.sha256(original.encode("utf-8")).hexdigest()[:12]
            target_relative = relative.with_name(f"{relative.stem}.__case_{digest}{relative.suffix}")
        target = target_relative.as_posix()
        if target.casefold() in used:
            raise RuntimeError(f"normalized path collision: {target}")
        used.add(target.casefold())
        output = destination / target_relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, output)
        mapping[original] = target

    (destination / "artifact-path-map.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "policy": "casefold-colliding paths receive a deterministic __case_<sha256-12> suffix",
                "files": mapping,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return mapping


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: normalize_artifact_paths.py SOURCE DESTINATION", file=sys.stderr)
        return 2
    mapping = normalize_tree(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Staged {len(mapping)} files; renamed {sum(k != v for k, v in mapping.items())} case-colliding paths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Fail-closed prerequisite gate before launching Kaggle RL."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from tools.verify_parity import load_trace


REQUIRED_APPROVALS = (
    "all_floors_verified",
    "all_events_verified",
    "pygame_approved",
    "html5_approved",
    "ending_verified",
)


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_non_finite(value):
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def load_signoff(path: Path) -> dict:
    """Load approvals strictly; duplicate keys and NaN/Infinity must fail closed."""
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
    except (json.JSONDecodeError, UnicodeError, ValueError) as exc:
        raise ValueError(f"invalid strict parity signoff JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("parity signoff must be a JSON object")
    return value


def verify(evidence: dict, repository_root: Path | None = None) -> None:
    """Validate sign-off shape and bind every replay reference to real JSONL traces."""
    if not isinstance(evidence, dict):
        raise ValueError("parity signoff must be a JSON object")
    for field in REQUIRED_APPROVALS:
        if evidence.get(field) is not True:
            raise ValueError(f"{field} must be explicitly true")

    root = (repository_root or Path.cwd()).resolve()
    digest = evidence.get("original_swf_sha256")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None:
        raise ValueError("original_swf_sha256 must be exactly 64 hexadecimal characters")

    swf_path = (root / "game.swf").resolve()
    if not swf_path.is_file() or root not in swf_path.parents:
        raise ValueError("repository root game.swf is missing or resolves outside repository")
    actual_digest = hashlib.sha256(swf_path.read_bytes()).hexdigest()
    if digest.lower() != actual_digest:
        raise ValueError("original_swf_sha256 does not match repository game.swf")

    references = evidence.get("replay_evidence")
    if (not isinstance(references, list) or not references or
            any(not isinstance(item, str) or not item.strip() for item in references)):
        raise ValueError("replay_evidence must be a non-empty list of file references")

    for reference in references:
        candidate = Path(reference)
        if candidate.is_absolute():
            raise ValueError("replay_evidence references must be repository-relative")
        resolved = (root / candidate).resolve()
        if root not in resolved.parents or not resolved.is_file():
            raise ValueError(f"replay_evidence file is missing or outside repository: {reference}")
        try:
            load_trace(resolved)
        except (ValueError, UnicodeError) as exc:
            raise ValueError(f"replay_evidence is not a valid non-empty action/state JSONL trace: {reference}: {exc}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence/parity_signoff.json"))
    args = parser.parse_args()
    if not args.evidence.is_file():
        sys.exit("TRAINING BLOCKED: parity signoff file missing. Do not train on invented rules.")
    try:
        verify(load_signoff(args.evidence))
    except (ValueError, json.JSONDecodeError) as exc:
        sys.exit("TRAINING BLOCKED: " + str(exc))
    print("Prerequisite declaration and referenced JSONL traces validated; human parity approval remains required.")


if __name__ == "__main__":
    main()

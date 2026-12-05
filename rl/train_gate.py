"""Fail-closed prerequisite gate before launching Kaggle RL."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


REQUIRED_APPROVALS = (
    "all_floors_verified",
    "all_events_verified",
    "pygame_approved",
    "html5_approved",
    "ending_verified",
)


def verify(evidence: dict) -> None:
    """Validate the sign-off declaration's shape, not merely its truthiness.

    Supporting replay files must still be independently inspected before training.
    """
    if not isinstance(evidence, dict):
        raise ValueError("parity signoff must be a JSON object")
    for field in REQUIRED_APPROVALS:
        if evidence.get(field) is not True:
            raise ValueError(f"{field} must be explicitly true")
    digest = evidence.get("original_swf_sha256")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None:
        raise ValueError("original_swf_sha256 must be exactly 64 hexadecimal characters")
    references = evidence.get("replay_evidence")
    if (not isinstance(references, list) or not references or
            any(not isinstance(item, str) or not item.strip() for item in references)):
        raise ValueError("replay_evidence must be a non-empty list of file references")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence/parity_signoff.json"))
    args = parser.parse_args()
    if not args.evidence.is_file():
        sys.exit("TRAINING BLOCKED: parity signoff file missing. Do not train on invented rules.")
    try:
        verify(json.loads(args.evidence.read_text(encoding="utf-8")))
    except (ValueError, json.JSONDecodeError) as exc:
        sys.exit("TRAINING BLOCKED: " + str(exc))
    print("Prerequisite declaration found; independently check supporting files before Kaggle training.")


if __name__ == "__main__":
    main()

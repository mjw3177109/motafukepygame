"""Strict JSONL replay comparison. Never approves a port with missing evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_non_finite(value):
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def load_trace(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ValueError("empty replay trace: " + str(path))
    trace = []
    for index, line in enumerate(lines, 1):
        try:
            value = json.loads(
                line,
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_non_finite,
            )
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"{path}:{index} invalid strict JSON: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{index} expected object")
        action = value.get("action")
        state = value.get("state")
        if not isinstance(action, str) or not action.strip():
            raise ValueError(f"{path}:{index} action must be a non-empty string")
        if not isinstance(state, dict):
            raise ValueError(f"{path}:{index} state must be an object")
        trace.append(value)
    return trace


def compare(golden: list[dict], candidate: list[dict]) -> list[dict]:
    differences = []
    if len(golden) != len(candidate):
        differences.append({"kind": "length", "original": len(golden), "candidate": len(candidate)})
    for i, (expected, actual) in enumerate(zip(golden, candidate)):
        if expected != actual:
            differences.append({"kind": "step", "step": i,
                                "original": expected, "candidate": actual})
    return differences


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--golden", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    golden = load_trace(args.golden)
    candidate = load_trace(args.candidate)
    diffs = compare(golden, candidate)
    report = {"status": "pass" if not diffs else "fail",
              "steps_original": len(golden), "steps_candidate": len(candidate),
              "difference_count": len(diffs), "differences": diffs[:20],
              "scope": "supplied replay traces only; NOT a whole-game certification"}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if diffs:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

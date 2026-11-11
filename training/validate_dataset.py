#!/usr/bin/env python3
"""Validate Eleptical's governed JSONL training-data contract."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

REQUIRED = {
    "id", "task", "language", "input", "target", "source",
    "license", "review_status", "split",
}
ALLOWED_LANGUAGES = {"en", "hi"}
ALLOWED_SPLITS = {"train", "validation", "test"}
ALLOWED_REVIEW = {"approved", "pending", "rejected"}
SECRET_PATTERNS = (
    re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,})\b"),
    re.compile(r"(?i)\b(api[_ -]?key|password|secret)\s*[:=]\s*\S+"),
)


def validate(path: Path) -> list[str]:
    """Return all validation errors without crashing on malformed records."""
    errors: list[str] = []
    seen: set[str] = set()

    try:
        if not path.is_file():
            return [f"dataset is not a regular file: {path}"]
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [f"cannot read {path}: {exc}"]

    if not lines:
        return ["dataset is empty"]

    for number, raw in enumerate(lines, 1):
        if not raw.strip():
            errors.append(f"line {number}: blank lines are not allowed")
            continue
        try:
            row: Any = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(row, dict):
            errors.append(f"line {number}: record must be a JSON object")
            continue

        missing = REQUIRED - row.keys()
        extra = row.keys() - REQUIRED
        if missing:
            errors.append(f"line {number}: missing fields: {', '.join(sorted(missing))}")
        if extra:
            errors.append(f"line {number}: unexpected fields: {', '.join(sorted(extra))}")

        # Validate types before hashing IDs, comparing enums, or scanning text.
        malformed = False
        for field in REQUIRED & row.keys():
            value = row[field]
            if not isinstance(value, str) or not value.strip():
                errors.append(f"line {number}: {field} must be a non-empty string")
                malformed = True
        if missing or malformed:
            continue

        record_id = row["id"]
        if record_id in seen:
            errors.append(f"line {number}: duplicate id {record_id!r}")
        seen.add(record_id)

        if row["language"] not in ALLOWED_LANGUAGES:
            errors.append(f"line {number}: unsupported language {row['language']!r}")
        if row["split"] not in ALLOWED_SPLITS:
            errors.append(f"line {number}: invalid split {row['split']!r}")
        if row["review_status"] not in ALLOWED_REVIEW:
            errors.append(f"line {number}: invalid review_status {row['review_status']!r}")
        if row["review_status"] != "approved":
            errors.append(f"line {number}: record is not approved for training")

        for field in ("input", "target", "source"):
            if any(pattern.search(row[field]) for pattern in SECRET_PATTERNS):
                errors.append(f"line {number}: possible secret detected in {field}")

        if row["license"] != "synthetic" and not row["source"].lower().startswith(("http://", "https://")):
            errors.append(f"line {number}: non-synthetic source needs an HTTP(S) provenance reference")

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python training/validate_dataset.py PATH.jsonl", file=sys.stderr)
        return 2
    errors = validate(Path(argv[1]))
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors))
        return 1
    print(f"VALID: {argv[1]} (schema, provenance, review, split and secret checks passed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

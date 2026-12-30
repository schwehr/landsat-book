#!/usr/bin/env python3
"""Append a validated JSONL record to LEDGER.md with monotonically increasing seq."""

from __future__ import annotations

import argparse
import datetime
import fcntl
import json
import re
import sys
from pathlib import Path

ALLOWED_TYPES = {
    "user_prompt",
    "decision",
    "topic_analysis",
    "subagent_prompt",
    "research",
    "draft",
    "adversarial_review",
    "remediation",
    "verification",
    "commit",
}

REQUIRED_KEYS = {"seq", "timestamp", "stage", "type", "actor", "model", "summary", "details"}
UTC_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def load_ledger(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{idx}: invalid JSONL line: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"{path}:{idx}: JSONL line must be a JSON object")
        missing = REQUIRED_KEYS - set(obj.keys())
        if missing:
            raise ValueError(f"{path}:{idx}: missing keys {sorted(missing)}")
        if obj["seq"] != len(entries) + 1:
            raise ValueError(
                f"{path}:{idx}: expected seq={len(entries) + 1}, got {obj['seq']}"
            )
        if obj["type"] not in ALLOWED_TYPES:
            raise ValueError(f"{path}:{idx}: invalid type {obj['type']!r}")
        if not isinstance(obj["timestamp"], str) or not UTC_TS_RE.match(obj["timestamp"]):
            raise ValueError(
                f"{path}:{idx}: timestamp {obj['timestamp']!r} must match YYYY-MM-DDTHH:MM:SSZ"
            )
        for str_key in ("stage", "actor", "model", "summary"):
            if not isinstance(obj[str_key], str) or not obj[str_key].strip():
                raise ValueError(f"{path}:{idx}: {str_key} must be a non-empty string")
        if not isinstance(obj["details"], dict):
            raise ValueError(f"{path}:{idx}: details must be a JSON object")
        entries.append(obj)
    return entries


def append_entry(
    ledger_path: Path,
    stage: str,
    entry_type: str,
    actor: str,
    model: str,
    summary: str,
    details: dict,
    timestamp: str | None = None,
) -> dict:
    if entry_type not in ALLOWED_TYPES:
        raise ValueError(
            f"Unsupported type {entry_type!r}; allowed: {sorted(ALLOWED_TYPES)}"
        )
    if not isinstance(details, dict):
        raise ValueError("details must be a JSON object")

    ts = timestamp or datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0
    ).isoformat().replace("+00:00", "Z")
    if not UTC_TS_RE.match(ts):
        raise ValueError(f"timestamp {ts!r} must match YYYY-MM-DDTHH:MM:SSZ")

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            entries = load_ledger(ledger_path)
            next_seq = len(entries) + 1
            record = {
                "seq": next_seq,
                "timestamp": ts,
                "stage": stage,
                "type": entry_type,
                "actor": actor,
                "model": model,
                "summary": summary,
                "details": details,
            }
            line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            fh.seek(0, 2)
            fh.write(line + "\n")
            fh.flush()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description="Append an entry to LEDGER.md")
    parser.add_argument("--ledger", default="LEDGER.md", type=Path)
    parser.add_argument("--stage")
    parser.add_argument("--type", dest="entry_type")
    parser.add_argument("--actor")
    parser.add_argument("--model")
    parser.add_argument("--summary")
    parser.add_argument(
        "--details",
        default="{}",
        help="JSON object string for details, or '-' to read JSON from stdin",
    )
    parser.add_argument("--timestamp", default=None)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate existing LEDGER.md without appending",
    )
    args = parser.parse_args()

    if args.validate_only:
        entries = load_ledger(args.ledger)
        print(f"LEDGER.md valid: {len(entries)} entries")
        return 0

    for flag in ("stage", "entry_type", "actor", "model", "summary"):
        if not getattr(args, flag):
            parser.error(f"Missing required argument for append mode: --{flag}")

    raw_details = sys.stdin.read() if args.details == "-" else args.details
    details = json.loads(raw_details)
    record = append_entry(
        ledger_path=args.ledger,
        stage=args.stage,
        entry_type=args.entry_type,
        actor=args.actor,
        model=args.model,
        summary=args.summary,
        details=details,
        timestamp=args.timestamp,
    )
    print(f"Appended seq={record['seq']} ({record['type']}) to {args.ledger}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

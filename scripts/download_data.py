"""Prefetch EDF files in parallel.

Usage:
    .venv\\Scripts\\python.exe scripts\\download_data.py --subjects 1-30 --workers 4
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data import prefetch  # noqa: E402


def parse_subjects(text: str) -> list[int]:
    out: list[int] = []
    for part in [p.strip() for p in text.split(",") if p.strip()]:
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subjects", default="1-30", help="e.g. 1-30 or 1,2,3")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    subjects = parse_subjects(args.subjects)
    ok, failed = prefetch(subjects, [1, 2], workers=args.workers)
    print(f"done: {len(ok)} ok, {len(failed)} failed")
    if failed:
        print("failed (retry later):", failed[:10])
        sys.exit(1)


if __name__ == "__main__":
    main()

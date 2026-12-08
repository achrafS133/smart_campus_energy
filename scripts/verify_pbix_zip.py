#!/usr/bin/env python3
"""Validate .pbix ZIP structure for Power BI Desktop compatibility."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

# Allow running from repo root or scripts/
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pbix_repack import validate_pbix_zip


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]] or [
        Path("campus_energy_FIXED.pbix"),
        Path("campus_energy_backup.pbix"),
        Path("campus_energy_v2.pbix"),
    ]
    failed = 0
    for path in paths:
        if not path.exists():
            print(f"MISSING: {path}")
            failed += 1
            continue
        warnings = validate_pbix_zip(path)
        with zipfile.ZipFile(path) as z:
            layout = json.loads(z.read("Report/Layout"))
            pages = [s.get("displayName") for s in layout.get("sections", [])]
        status = "OK" if not warnings else "FAIL"
        print(f"[{status}] {path.name} ({path.stat().st_size:,} B) pages={pages}")
        for w in warnings:
            print(f"  ! {w}")
        if warnings:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

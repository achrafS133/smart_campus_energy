#!/usr/bin/env python3
"""Validate campus_energy_FIXED.pbix: DataModel unchanged, layout has 4 pages."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
backup = REPO / "campus_energy_backup.pbix"
fixed = REPO / "campus_energy_FIXED.pbix"


def dm_hash(path: Path) -> tuple[int, str]:
    with zipfile.ZipFile(path) as z:
        dm = z.read("DataModel")
        return len(dm), hashlib.sha256(dm).hexdigest()


def main() -> int:
    if not fixed.exists():
        print("ERROR: campus_energy_FIXED.pbix not found")
        return 1

    b_size, b_hash = dm_hash(backup)
    f_size, f_hash = dm_hash(fixed)

    with zipfile.ZipFile(backup) as zb, zipfile.ZipFile(fixed) as zf:
        b_names = zb.namelist()
        f_names = zf.namelist()
        changed = [
            n
            for n in b_names
            if hashlib.sha256(zb.read(n)).digest() != hashlib.sha256(zf.read(n)).digest()
        ]
        layout = json.loads(zf.read("Report/Layout"))
        pages = [s["displayName"] for s in layout["sections"]]

    print("=== DataModel ===")
    print(f"  backup bytes: {b_size:,}")
    print(f"  fixed  bytes: {f_size:,}")
    print(f"  identical:    {b_hash == f_hash}")

    print("=== ZIP structure ===")
    print(f"  first entry:  {f_names[0]}")
    print(f"  last entry:   {f_names[-1]}")
    print(f"  order match:  {b_names == f_names}")
    dm_info = zipfile.ZipFile(fixed).getinfo("DataModel")
    print(f"  DataModel compress_type: {dm_info.compress_type} (0=STORED)")

    print("=== Changed members ===")
    for m in changed:
        print(f"  - {m}")

    print("=== Pages ===")
    for s in layout["sections"]:
        print(f"  {s['displayName']}: {len(s['visualContainers'])} visuals")

    ok = b_hash == f_hash and pages == ["Executive", "MLOps", "Drift", "IoT"]
    print(f"\nVALIDATION: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

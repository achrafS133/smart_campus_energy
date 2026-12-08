"""Upload ASHRAE data/ to GCS raw bucket."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from gcloud_util import find_gcloud, gcloud_run  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[2] / "project"
DATA = PROJECT_DIR / "data"
BUCKET = "smart-eng-raw-pfe-smart-eng-achraf"
DEST = f"gs://{BUCKET}/ashrae/"


def main() -> None:
    if not DATA.exists():
        print(f"ERROR: {DATA} not found")
        sys.exit(1)

    print(f"Using: {find_gcloud()}")
    files = sorted(f for f in DATA.iterdir() if f.is_file())
    print(f"Uploading {len(files)} files to {DEST}")
    print("(train.csv is large - may take 10+ minutes)\n")

    for f in files:
        dest = f"{DEST}{f.name}"
        print(f"  -> {f.name} ({f.stat().st_size / 1e6:.1f} MB)")
        r = gcloud_run(["storage", "cp", str(f), dest], check=False)
        if r.returncode != 0:
            print(r.stderr or r.stdout)
            sys.exit(1)

    print("\nDone. Listing:")
    gcloud_run(["storage", "ls", DEST], check=False)


if __name__ == "__main__":
    main()

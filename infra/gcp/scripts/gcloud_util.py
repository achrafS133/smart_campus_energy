"""Helpers to call gcloud on Windows and authenticate Python GCS client."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_gcloud() -> str:
    for name in ("gcloud.cmd", "gcloud"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in (
        r"C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd",
        r"C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
    ):
        if os.path.isfile(candidate):
            return candidate
    print("ERROR: gcloud not found. Install Google Cloud SDK or add it to PATH.")
    sys.exit(1)


def gcloud_run(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = [find_gcloud()] + args
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def storage_client(project: str):
    """Build google.cloud.storage.Client using gcloud user credentials."""
    from google.cloud import storage
    from google.oauth2.credentials import Credentials

    r = gcloud_run(["auth", "print-access-token"])
    if r.returncode != 0:
        print("ERROR: gcloud auth failed. Run: gcloud auth login")
        print(r.stderr)
        sys.exit(1)
    token = r.stdout.strip()
    creds = Credentials(token=token)
    return storage.Client(project=project, credentials=creds)


def upload_file(local_path: str | Path, gcs_uri: str) -> None:
    r = gcloud_run(["storage", "cp", str(local_path), gcs_uri], check=False)
    if r.returncode != 0:
        print(f"ERROR uploading {local_path} -> {gcs_uri}")
        print(r.stderr or r.stdout)
        sys.exit(1)


def gcloud_credentials():
    """OAuth token from active gcloud user (works on Windows without ADC file)."""
    from google.oauth2.credentials import Credentials

    r = gcloud_run(["auth", "print-access-token"])
    if r.returncode != 0:
        print("ERROR: gcloud auth failed. Run: gcloud auth login")
        print(r.stderr)
        sys.exit(1)
    return Credentials(token=r.stdout.strip())


def pubsub_publisher():
    from google.cloud import pubsub_v1

    return pubsub_v1.PublisherClient(credentials=gcloud_credentials())

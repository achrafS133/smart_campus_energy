#!/usr/bin/env python3
"""Verify GitLab API access using GITLAB_TOKEN from the repo-root .env file.

Project: https://gitlab.com/achrafS133-group/pfe-smart-campus-energy

Usage:
    python scripts/gitlab_api_check.py

Dependencies (if not already installed):
    pip install python-dotenv requests

python-dotenv is also listed in apps/ml-api/requirements.txt.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from requests import Response

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"
GITLAB_API_BASE = "https://gitlab.com/api/v4"


def _fail(message: str, *, exit_code: int = 1) -> None:
    print(f"Error: {message}", file=sys.stderr)
    raise SystemExit(exit_code)


def _load_token() -> str:
    if not ENV_PATH.exists():
        _fail(
            f"Missing .env at repo root ({ENV_PATH}). "
            "Copy .env.example to .env and set GITLAB_TOKEN."
        )

    load_dotenv(ENV_PATH, override=True)
    token = os.environ.get("GITLAB_TOKEN", "").strip()
    if not token:
        _fail(
            "GITLAB_TOKEN is not set in .env. "
            "Add it to .env (see .env.example). "
            "Create a personal access token at https://gitlab.com/-/user_settings/personal_access_tokens"
        )
    return token


def _request(method: str, path: str, token: str, **params: object) -> Response:
    url = f"{GITLAB_API_BASE}{path}"
    headers = {"PRIVATE-TOKEN": token}
    try:
        response = requests.request(method, url, headers=headers, params=params, timeout=30)
    except requests.RequestException as exc:
        _fail(f"GitLab API request failed: {exc}")
    return response


def _token_diagnostics() -> str:
    """Non-secret hints for 401 troubleshooting."""
    parts: list[str] = []
    if ENV_PATH.exists():
        parts.append(f".env loaded from {ENV_PATH}")
    else:
        parts.append(f".env missing at {ENV_PATH}")
    token = os.environ.get("GITLAB_TOKEN", "").strip()
    if not token:
        parts.append("GITLAB_TOKEN empty after load")
        return "; ".join(parts)
    parts.append(f"GITLAB_TOKEN length={len(token)}")
    prefix = token[:6] if len(token) >= 6 else token
    parts.append(f"prefix={prefix!r}")
    if not (token.startswith("glpat-") or token.startswith("glptt-")):
        parts.append(
            "unexpected prefix (use PAT glpat- from User Settings > Access Tokens, "
            "not CI trigger / feed / deploy token)"
        )
    trigger = os.environ.get("GITLAB_TRIGGER_TOKEN", "").strip()
    if trigger and not token:
        parts.append("GITLAB_TRIGGER_TOKEN is set but GITLAB_TOKEN is not")
    return "; ".join(parts)


def _fail_http(method: str, path: str, response: Response) -> None:
    status = response.status_code
    detail = response.text.strip()
    if status == 403:
        _fail(
            f"{method} {path} failed (403 Forbidden). "
            "The token is valid but lacks permission for this resource. "
            "Ensure the token has api scope and you have access to the project. "
            f"Response: {detail}"
        )
    if status == 401:
        detail_hint = detail
        try:
            payload = response.json()
            if isinstance(payload, dict):
                desc = payload.get("error_description") or payload.get("message")
                err = payload.get("error")
                if desc:
                    detail_hint = str(desc)
                elif err:
                    detail_hint = str(err)
        except ValueError:
            pass
        _fail(
            "Authentication failed (401). "
            + detail_hint
            + "\nDiagnostics: "
            + _token_diagnostics()
        )
    _fail(f"{method} {path} failed ({status}): {detail}")


def _print_user(token: str) -> None:
    response = _request("GET", "/user", token)
    if not response.ok:
        _fail_http("GET", "/user", response)

    user = response.json()
    print("Authenticated user")
    print(f"  id:       {user.get('id')}")
    print(f"  username: {user.get('username')}")
    print(f"  name:     {user.get('name')}")
    print(f"  email:    {user.get('email')}")
    print(f"  web_url:  {user.get('web_url')}")


def _print_projects(token: str) -> None:
    response = _request(
        "GET",
        "/projects",
        token,
        membership="true",
        per_page=20,
        order_by="last_activity_at",
    )
    if not response.ok:
        _fail_http("GET", "/projects", response)

    projects = response.json()
    print(f"\nAccessible projects (membership=true, up to 20): {len(projects)}")
    if not projects:
        print("  (none)")
        return

    for project in projects:
        visibility = project.get("visibility", "?")
        print(
            f"  - {project.get('path_with_namespace')} "
            f"[{visibility}] -> {project.get('web_url')}"
        )


def main() -> None:
    token = _load_token()
    _print_user(token)
    _print_projects(token)
    print("\nGitLab API check completed successfully.")


if __name__ == "__main__":
    main()


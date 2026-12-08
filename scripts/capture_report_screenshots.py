"""Capture professional stack UI screenshots for the PFE report.

Uses Playwright (desktop viewport). Demo credentials only (compose defaults).
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "report-screenshots"
LATEX = ROOT / "latex_report" / "figures"

VIEWPORT = {"width": 1440, "height": 900}
TIMEOUT_MS = 45_000


def save(page, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    page.screenshot(path=str(path), full_page=False)
    print(f"[OK] {path} ({path.stat().st_size} bytes)")
    if LATEX.is_dir():
        dest = LATEX / name
        shutil.copy2(path, dest)
        print(f"     -> {dest}")
    return path


def wait_ready(page, url: str, extra_ms: int = 1500) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
    page.wait_for_timeout(extra_ms)


def login_grafana(page) -> None:
    wait_ready(page, "http://localhost:3000/login", 1200)
    # Capture login screen before auth
    save(page, "02-grafana-login.png")
    user = page.locator('input[name="user"]')
    pwd = page.locator('input[name="password"]')
    if user.count():
        user.fill("admin")
        pwd.fill("smarteng123")
        page.locator('button[type="submit"]').click()
        page.wait_for_timeout(2500)


def login_minio(page) -> None:
    wait_ready(page, "http://localhost:9001", 2000)
    # MinIO console login fields
    for sel in (
        'input[id="accessKey"]',
        'input[placeholder*="Username" i]',
        'input[name="accessKey"]',
        'input[type="text"]',
    ):
        loc = page.locator(sel).first
        if loc.count():
            try:
                loc.fill("minioadmin")
                break
            except Exception:
                continue
    for sel in (
        'input[id="secretKey"]',
        'input[placeholder*="Password" i]',
        'input[name="secretKey"]',
        'input[type="password"]',
    ):
        loc = page.locator(sel).first
        if loc.count():
            try:
                loc.fill("minioadmin")
                break
            except Exception:
                continue
    for sel in (
        'button:has-text("Login")',
        'button[type="submit"]',
        'button:has-text("Log in")',
    ):
        btn = page.locator(sel).first
        if btn.count():
            try:
                btn.click()
                break
            except Exception:
                continue
    page.wait_for_timeout(2500)
    # Dismiss AGPL license modal if present
    for sel in (
        'button:has-text("Acknowledge")',
        'button:has-text("OK")',
        'button:has-text("Accept")',
    ):
        btn = page.locator(sel).first
        if btn.count():
            try:
                btn.click(timeout=3000)
                page.wait_for_timeout(1500)
                break
            except Exception:
                continue
    page.wait_for_timeout(1000)


def login_emqx(page) -> None:
    wait_ready(page, "http://localhost:18083", 2000)
    # EMQX 5 default: admin / public
    for user_sel, pwd_sel in (
        ('input[name="username"]', 'input[name="password"]'),
        ('input[placeholder*="Username" i]', 'input[type="password"]'),
        ('input[type="text"]', 'input[type="password"]'),
    ):
        u = page.locator(user_sel).first
        p = page.locator(pwd_sel).first
        if u.count() and p.count():
            try:
                u.fill("admin")
                p.fill("public")
                page.locator('button[type="submit"], button:has-text("Login"), button:has-text("Sign in")').first.click()
                page.wait_for_timeout(2500)
                # EMQX first-login password change prompt
                skip = page.locator('a:has-text("Skip"), button:has-text("Skip")').first
                if skip.count():
                    try:
                        skip.click(timeout=3000)
                        page.wait_for_timeout(2000)
                    except Exception:
                        pass
                return
            except Exception:
                continue


def main() -> int:
    failures: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1.5)
        page = context.new_page()
        page.set_default_timeout(TIMEOUT_MS)

        shots = [
            ("01-mlflow-experiments.png", "http://localhost:5000/", None),
            ("03-prometheus-targets.png", "http://localhost:9090/targets", None),
            ("04-kafka-ui.png", "http://localhost:8080", None),
            ("06-ml-api-swagger.png", "http://localhost:8000/docs", None),
            ("07-brain-dashboard.png", "http://localhost:8091", None),
            ("08-horizonx-dashboard.png", "http://localhost:8888/dashboard.html", None),
            ("09-command-center.png", "http://localhost:5173", None),
        ]

        # MLflow + simple pages
        for name, url, _ in shots:
            try:
                wait_ready(page, url, 2200)
                # Expand Swagger tags if present
                if "docs" in url:
                    page.wait_for_timeout(1500)
                if "5000" in url:
                    for label in ("UM6P-Campus-Energy", "ASHRAE-Energy-Prediction"):
                        loc = page.locator(f"text={label}").first
                        if loc.count():
                            try:
                                loc.click(timeout=4000)
                                page.wait_for_timeout(2500)
                                break
                            except Exception:
                                continue
                if "5173" in url:
                    # Prefer command-center route if available
                    try:
                        page.goto(
                            "http://localhost:5173/command-center",
                            wait_until="domcontentloaded",
                            timeout=TIMEOUT_MS,
                        )
                        page.wait_for_timeout(2500)
                    except Exception:
                        pass
                save(page, name)
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                print(f"[FAIL] {name}: {exc}")

        # Grafana login + campus dashboard
        try:
            login_grafana(page)
            wait_ready(
                page,
                "http://localhost:3000/d/smart-eng-api/smart-eng-um6p-forecast-anomaly?orgId=1&refresh=10s",
                3500,
            )
            save(page, "11-grafana-campus-dashboard.png")
        except Exception as exc:
            failures.append(f"grafana: {exc}")
            print(f"[FAIL] grafana: {exc}")

        # MinIO console (logged in)
        try:
            login_minio(page)
            save(page, "05-minio-console.png")
        except Exception as exc:
            failures.append(f"minio: {exc}")
            print(f"[FAIL] minio: {exc}")

        # EMQX dashboard
        try:
            login_emqx(page)
            save(page, "10-emqx-dashboard.png")
        except Exception as exc:
            failures.append(f"emqx: {exc}")
            print(f"[FAIL] emqx: {exc}")

        browser.close()

    print("\n=== Summary ===")
    if failures:
        print(f"{len(failures)} failure(s):")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("All screenshots captured.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

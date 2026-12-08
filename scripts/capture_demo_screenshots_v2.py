#!/usr/bin/env python3
"""Capture dated v2 demo screenshots (Aug 2026)."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

DATE_TAG = "2026-08-02"
VIEWPORT = {"width": 1920, "height": 1080}

PREDICT_PAYLOAD = {
    "building_id": 0,
    "features": {
        "hour_sin": 0.0,
        "hour_cos": 1.0,
        "dow_sin": 0.0,
        "dow_cos": 1.0,
        "month_sin": 0.0,
        "month_cos": 1.0,
        "is_weekend": 0,
        "is_holiday": 0,
        "lag_1h": 12.5,
        "lag_24h": 11.8,
        "lag_168h": 10.2,
        "rolling_mean_24h": 11.0,
        "rolling_std_24h": 1.2,
        "rolling_mean_168h": 10.5,
        "rolling_std_168h": 1.5,
        "air_temperature": 22.0,
        "dew_temperature": 10.0,
        "wind_speed": 2.5,
        "cloud_coverage": 2.0,
        "sea_level_pressure": 1013.0,
        "HDD": 0.0,
        "CDD": 1.5,
        "temp_x_hour": 308.0,
        "square_feet": 5000.0,
    },
}

CAPTURES: list[tuple[str, str, int, str | None, str | None]] = [
    (
        f"command_center_executive_dashboard_v2_{DATE_TAG}.png",
        "http://127.0.0.1:5173/command-center",
        8000,
        None,
        "command_center",
    ),
    (
        f"fastapi_swagger_v2_{DATE_TAG}.png",
        "http://127.0.0.1:8000/docs",
        4000,
        None,
        None,
    ),
    (
        f"mlflow_ui_v2_{DATE_TAG}.png",
        "http://127.0.0.1:5000",
        3500,
        None,
        None,
    ),
    (
        f"grafana_dashboard_v2_{DATE_TAG}.png",
        "http://127.0.0.1:3000/d/smart-eng-api/smart-eng-api",
        5000,
        "grafana",
        None,
    ),
    (
        f"brain_chat_v2_{DATE_TAG}.png",
        "http://127.0.0.1:8091/",
        4000,
        None,
        None,
    ),
    (
        f"kafka_ui_v2_{DATE_TAG}.png",
        "http://127.0.0.1:8080/ui/clusters/local/all-topics",
        4500,
        None,
        None,
    ),
    (
        f"prometheus_v2_{DATE_TAG}.png",
        "http://127.0.0.1:9090/graph?g0.expr=predictions_total&g0.tab=0",
        3500,
        None,
        None,
    ),
]


def post_json(url: str, payload: dict, n: int = 40) -> None:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    ok = 0
    for _ in range(n):
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                resp.read()
            ok += 1
        except urllib.error.HTTPError:
            pass
        time.sleep(0.05)
    print(f"API predictions sent: {ok}/{n}")


def login_grafana(page) -> None:
    page.goto("http://127.0.0.1:3000/login", wait_until="load", timeout=60000)
    if page.locator('input[name="user"]').count():
        page.fill('input[name="user"]', "admin")
        page.fill('input[name="password"]', "smarteng123")
        page.click('button[type="submit"]')
        page.wait_for_load_state("load", timeout=30000)


def wait_command_center(page) -> None:
    selectors = [
        "canvas",
        "svg",
        "[data-testid]",
        "h1",
        "h2",
        "main",
    ]
    for sel in selectors:
        try:
            page.wait_for_selector(sel, timeout=25000)
            break
        except Exception:
            continue
    page.wait_for_timeout(3000)
    body_text = page.inner_text("body")
    if len(body_text.strip()) < 40:
        page.wait_for_timeout(5000)


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed", file=sys.stderr)
        return 1

    post_json("http://127.0.0.1:8000/predict", PREDICT_PAYLOAD, 50)
    results: list[tuple[str, str]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, url, wait_ms, login, special in CAPTURES:
            dest = OUT / name
            page = browser.new_page(viewport=VIEWPORT)
            status = "OK"
            try:
                if login == "grafana":
                    login_grafana(page)
                page.goto(url, wait_until="networkidle", timeout=120000)
                if special == "command_center":
                    wait_command_center(page)
                page.wait_for_timeout(wait_ms)
                page.screenshot(path=str(dest), full_page=False)
                kb = dest.stat().st_size // 1024
                print(f"OK  {dest.name} ({kb} KB)")
                results.append((name, "OK"))
            except Exception as exc:
                status = f"FAIL: {exc}"
                print(f"FAIL {name}: {exc}")
                results.append((name, status))
            finally:
                page.close()
        browser.close()

    print("\nSaved under:", OUT)
    for name, st in results:
        print(f"  {name}: {st}")
    return 0 if all(st == "OK" for _, st in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())

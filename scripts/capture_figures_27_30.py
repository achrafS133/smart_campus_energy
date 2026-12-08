#!/usr/bin/env python3
"""Refresh rapport figures 27-30 (MLOps + Cloud Run)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "screenshots"
CLOUD_DOCS = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs"
CLOUD_PREDICT = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/predict"


def capture_cloud_swagger() -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright missing")
        return False

    dest = OUT / "cloud_run_swagger_api.png"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.goto(CLOUD_DOCS, wait_until="networkidle", timeout=90000)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(dest), full_page=True)
            print(f"OK  {dest.name} ({dest.stat().st_size // 1024} KB)")
            return True
        except Exception as exc:
            print(f"FAIL cloud swagger: {exc}")
            return False
        finally:
            browser.close()


def capture_mlflow() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return

    captures = [
        ("mlflow_models_registry.png", "http://127.0.0.1:5000/#/models/ashrae-xgboost-elec", 3000),
        ("mlflow_experiments.png", "http://127.0.0.1:5000", 2500),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, url, wait in captures:
            dest = OUT / name
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                page.goto(url, wait_until="load", timeout=30000)
                page.wait_for_timeout(wait)
                page.screenshot(path=str(dest), full_page=True)
                print(f"OK  {name}")
            except Exception as exc:
                print(f"SKIP {name}: {exc}")
            finally:
                page.close()
        browser.close()


def capture_prometheus_or_metrics() -> None:
    """Prometheus UI if stack up; else terminal-style /metrics snapshot."""
    try:
        from playwright.sync_api import sync_playwright
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return

    prom_url = "http://127.0.0.1:9090/graph?g0.expr=predictions_total&g0.tab=0"
    dest = OUT / "prometheus_predictions_total.png"
    ok = False
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.goto(prom_url, wait_until="load", timeout=15000)
            page.wait_for_timeout(3000)
            page.screenshot(path=str(dest), full_page=True)
            print(f"OK  prometheus (live)")
            ok = True
        except Exception:
            pass
        finally:
            browser.close()

    if ok:
        return

    import urllib.request

    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/metrics", timeout=5) as resp:
            text = resp.read().decode("utf-8", errors="replace")
    except OSError:
        print("SKIP prometheus/metrics — stack offline")
        return

    lines = [ln for ln in text.splitlines() if "prediction" in ln.lower()][:18]
    if not lines:
        lines = text.splitlines()[:12]

    bg = (30, 30, 30)
    img = Image.new("RGB", (1400, 520), bg)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("consola.ttf", 16)
        title_f = ImageFont.truetype("consola.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
        title_f = font

    draw.text((24, 16), "FastAPI /metrics — Prometheus exposition (localhost:8000)", fill=(100, 180, 255), font=title_f)
    y = 56
    for line in lines:
        color = (80, 200, 120) if "predictions_total" in line else (230, 230, 230)
        draw.text((24, y), line[:120], fill=color, font=font)
        y += 26
    img.save(dest, "PNG")
    print(f"OK  prometheus fallback metrics terminal ({dest.stat().st_size // 1024} KB)")


def regenerate_cloud_predict_terminal() -> None:
    script = ROOT / "scripts" / "_generate_doc_screenshots.py"
    if script.exists():
        code = (
            "import sys; sys.path.insert(0, r'%s'); "
            "from _generate_doc_screenshots import cloud_run_predict_shot; "
            "cloud_run_predict_shot()"
        ) % str(ROOT / "scripts")
        subprocess.run([sys.executable, "-c", code], check=False)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print("=== Figures 27-30 refresh ===")
    capture_mlflow()
    capture_prometheus_or_metrics()
    capture_cloud_swagger()
    regenerate_cloud_predict_terminal()
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

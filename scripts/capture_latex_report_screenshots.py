"""Capture LaTeX report screenshots to pipelines/screenshots and ch2_ch3."""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT_DIRS = [
    ROOT / "latex_report" / "figures" / "pipelines" / "screenshots",
    ROOT / "latex_report" / "figures" / "ch2_ch3",
]
VIEWPORT = {"width": 1440, "height": 900}
TIMEOUT_MS = 60_000
BRAIN_QUERY = "Quelle est la charge campus et le WAPE du modèle LightGBM?"


def ensure_dirs() -> None:
    for d in OUT_DIRS:
        d.mkdir(parents=True, exist_ok=True)


def save(page, name: str) -> list[Path]:
    paths: list[Path] = []
    for d in OUT_DIRS:
        path = d / name
        page.screenshot(path=str(path), full_page=False)
        paths.append(path)
        print(f"[OK] {path} ({path.stat().st_size:,} bytes)")
    return paths


def wait_ready(page, url: str, extra_ms: int = 2000) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
    page.wait_for_timeout(extra_ms)


def login_grafana(page) -> None:
    wait_ready(page, "http://localhost:3000/login", 1200)
    user = page.locator('input[name="user"]')
    if user.count():
        user.fill("admin")
        page.locator('input[name="password"]').fill("smarteng123")
        page.locator('button[type="submit"]').click()
        page.wait_for_timeout(2500)


def login_emqx(page) -> None:
    wait_ready(page, "http://localhost:18083", 2000)
    for user_sel, pwd_sel in (
        ('input[name="username"]', 'input[name="password"]'),
        ('input[placeholder*="Username" i]', 'input[type="password"]'),
    ):
        u = page.locator(user_sel).first
        p = page.locator(pwd_sel).first
        if u.count() and p.count():
            try:
                u.fill("admin")
                p.fill("public")
                page.locator(
                    'button[type="submit"], button:has-text("Login"), button:has-text("Sign in")'
                ).first.click()
                page.wait_for_timeout(2500)
                skip = page.locator('a:has-text("Skip"), button:has-text("Skip")').first
                if skip.count():
                    try:
                        skip.click(timeout=3000)
                        page.wait_for_timeout(1500)
                    except Exception:
                        pass
                return
            except Exception:
                continue


def capture_brain_chat(page) -> str:
    wait_ready(page, "http://localhost:8091", 2500)
    page.locator("#input").fill(BRAIN_QUERY)
    page.locator("#sendBtn").click()
    page.wait_for_timeout(8000)
    for _ in range(12):
        body = page.inner_text("body")
        if "Sources:" in body or "Sources :" in body or "WAPE" in body.upper():
            break
        page.wait_for_timeout(2000)
    sources_tab = page.locator('[data-tab="sources"]')
    if sources_tab.count():
        sources_tab.click()
        page.wait_for_timeout(1500)
    summary = ""
    try:
        summary = page.locator("#answer, .answer, .message-assistant, main").first.inner_text(timeout=3000)
    except Exception:
        summary = page.inner_text("body")[:800]
    save(page, "30_brain_chat_sse.png")
    return summary.strip()


def kafka_offsets_visible(page) -> str:
    text = page.inner_text("body")
    import re

    offsets = re.findall(r"\b(\d{2,})\b", text)
    has_positive = any(int(x) > 0 for x in offsets[:20]) if offsets else False
    return f"positive_offsets_detected={has_positive}; sample_offsets={offsets[:8]}"


def main() -> int:
    ensure_dirs()
    failures: list[str] = []
    kafka_info = ""
    brain_summary = ""

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1.5)
        page = context.new_page()
        page.set_default_timeout(TIMEOUT_MS)

        simple = [
            ("01-mlflow-experiments.png", "http://localhost:5000/", 2500),
            ("06-ml-api-swagger.png", "http://localhost:8000/docs", 2000),
            ("07-brain-dashboard.png", "http://localhost:8091", 2500),
            (
                "09-command-center.png",
                "http://localhost:5173/command-center",
                3500,
            ),
            (
                "04-kafka-ui-active.png",
                "http://localhost:8080/ui/clusters/local/all-topics",
                3000,
            ),
        ]

        for name, url, wait_ms in simple:
            try:
                wait_ready(page, url, wait_ms)
                if "5000" in url:
                    for label in ("UM6P-Campus-Energy", "um6p", "Experiments"):
                        loc = page.locator(f"text={label}").first
                        if loc.count():
                            try:
                                loc.click(timeout=3000)
                                page.wait_for_timeout(1500)
                            except Exception:
                                pass
                if name == "04-kafka-ui-active.png":
                    kafka_info = kafka_offsets_visible(page)
                save(page, name)
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                print(f"[FAIL] {name}: {exc}")

        try:
            login_grafana(page)
            wait_ready(
                page,
                "http://localhost:3000/d/smart-eng-api/smart-eng-um6p-forecast-anomaly?orgId=1&refresh=10s",
                4000,
            )
            save(page, "27_grafana.png")
        except Exception as exc:
            failures.append(f"27_grafana.png: {exc}")
            print(f"[FAIL] grafana: {exc}")

        try:
            login_emqx(page)
            save(page, "10-emqx-dashboard.png")
        except Exception as exc:
            failures.append(f"10-emqx-dashboard.png: {exc}")
            print(f"[FAIL] emqx: {exc}")

        try:
            brain_summary = capture_brain_chat(page)
            print(f"[Brain] {brain_summary[:400]}")
        except Exception as exc:
            failures.append(f"30_brain_chat_sse.png: {exc}")
            print(f"[FAIL] brain chat: {exc}")

        browser.close()

    print("\n=== Summary ===")
    print(f"Kafka: {kafka_info or 'n/a'}")
    print(f"Brain: {brain_summary[:500] if brain_summary else 'n/a'}")
    if failures:
        for f in failures:
            print(f"  FAIL: {f}")
        return 1
    print("All screenshots captured.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

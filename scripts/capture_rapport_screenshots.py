#!/usr/bin/env python3
"""Capture project screenshots for mémoire / presentation."""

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

CAPTURES = [
    ("portal_home.png", "http://127.0.0.1:3000", 2500, None),
    ("chatbot_campus_advisor.png", "http://127.0.0.1:8091", 2500, None),
    ("horizonx_um6p_dashboard.png", "http://127.0.0.1:8888/dashboard.html", 3500, None),
    ("fastapi_swagger_docs.png", "http://127.0.0.1:8000/docs", 3000, None),
    ("emqx_dashboard.png", "http://127.0.0.1:18083", 3000, "emqx"),
    # Optional — only if Smart-Eng docker stack is running (Grafana not on :3000 when portal is up)
    ("grafana_smart_eng_api.png", "http://127.0.0.1:3000/d/smart-eng-api/smart-eng-api", 4000, "grafana"),
    ("prometheus_predictions_total.png", "http://127.0.0.1:9090/graph?g0.expr=predictions_total&g0.tab=0", 3500, None),
    ("kafka_ui_topics.png", "http://127.0.0.1:8080/ui/clusters/local/all-topics", 3500, None),
    ("mlflow_experiments.png", "http://127.0.0.1:5000", 3000, None),
]


def post_json(url: str, payload: dict, n: int = 40) -> None:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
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


def login_emqx(page) -> None:
    page.goto("http://127.0.0.1:18083", wait_until="load", timeout=60000)
    for sel in ['input[placeholder="Username"]', 'input[name="username"]', "#username"]:
        if page.locator(sel).count():
            page.fill(sel, "admin")
            break
    for sel in ['input[placeholder="Password"]', 'input[name="password"]', "#password"]:
        if page.locator(sel).count():
            page.fill(sel, "public")
            break
    for sel in ['button:has-text("Login")', 'button[type="submit"]']:
        if page.locator(sel).count():
            page.click(sel)
            break
    page.wait_for_timeout(2000)


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed", file=sys.stderr)
        return 1

    post_json("http://127.0.0.1:8000/predict", PREDICT_PAYLOAD, 50)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        for name, url, wait_ms, login in CAPTURES:
            dest = OUT / name
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                if login == "grafana":
                    login_grafana(page)
                elif login == "emqx":
                    login_emqx(page)
                page.goto(url, wait_until="load", timeout=90000)
                page.wait_for_timeout(wait_ms)
                page.screenshot(path=str(dest), full_page=True)
                print(f"OK  {dest.name} ({dest.stat().st_size // 1024} KB)")
            except Exception as exc:  # noqa: BLE001
                print(f"FAIL {name}: {exc}")
            finally:
                page.close()

        browser.close()

    readme = OUT / "README.md"
    readme.write_text(
        "# Captures d'écran — Smart Campus / Smart-Eng\n\n"
        "| Fichier | Description |\n"
        "|---------|-------------|\n"
        "| portal_home.png | Portail Smart Campus Hub (Next.js) |\n"
        "| chatbot_campus_advisor.png | Campus Energy Advisor (Graph-RAG) |\n"
        "| horizonx_um6p_dashboard.png | Dashboard IoT UM6P Benguerir (HorizonX) |\n"
        "| grafana_smart_eng_api.png | Grafana — métriques API Smart-Eng |\n"
        "| prometheus_predictions_total.png | Prometheus — compteur predictions_total |\n"
        "| kafka_ui_topics.png | Kafka UI — topics raw_consumption / raw_weather |\n"
        "| fastapi_swagger_docs.png | FastAPI Swagger — endpoint /predict |\n"
        "| mlflow_experiments.png | MLflow — registre de modèles |\n"
        "| emqx_dashboard.png | EMQX — broker MQTT campus |\n",
        encoding="utf-8",
    )
    print(f"Saved to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

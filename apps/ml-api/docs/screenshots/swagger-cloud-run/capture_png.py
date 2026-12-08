"""Capture professional PNG screenshots from HTML assets + live Swagger."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
BASE_URL = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs"

HTML_PAGES = [
    "01_api_overview.html",
    "02_health_validate.html",
    "03_model_info.html",
    "04_predict_realistic.html",
    "05_anomaly_normal.html",
    "06_anomaly_detected.html",
]


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)

        for html in HTML_PAGES:
            path = OUT / html
            png = OUT / html.replace(".html", ".png")
            page.goto(path.as_uri(), wait_until="networkidle")
            page.screenshot(path=str(png), full_page=True)
            print(f"PNG {png.name} ({png.stat().st_size // 1024} KB)")

        page.goto(BASE_URL, wait_until="networkidle")
        page.wait_for_timeout(1500)
        live = OUT / "07_swagger_live_docs.png"
        page.screenshot(path=str(live), full_page=True)
        print(f"PNG {live.name} ({live.stat().st_size // 1024} KB)")

        browser.close()


if __name__ == "__main__":
    main()

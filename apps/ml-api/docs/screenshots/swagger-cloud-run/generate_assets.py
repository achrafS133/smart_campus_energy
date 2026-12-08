"""Generate Swagger-style HTML pages + fetch live API data for rapport screenshots."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

BASE = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app"
OUT = Path(__file__).resolve().parent

PREDICT_BODY = {
    "building_id": 1,
    "features": {
        "hour_sin": 0.5,
        "hour_cos": 0.866,
        "dow_sin": 0.782,
        "dow_cos": 0.623,
        "month_sin": -0.5,
        "month_cos": -0.866,
        "doy_sin": 0.3,
        "doy_cos": 0.95,
        "is_weekend": 0,
        "is_break": 0,
        "load_lag_1h": 240,
        "load_lag_24h": 235,
        "load_lag_168h": 230,
        "rolling_mean_24h": 238,
        "rolling_std_24h": 10,
        "rolling_mean_168h": 236,
        "temperature_c": 24,
        "relative_humidity_pct": 40,
        "temp_x_hour": 336,
        "HDD": 0,
        "CDD": 6,
        "temp_x_humidity": 960,
        "wind_speed": 3.5,
    },
}

ANOMALY_NORMAL = {
    "building_id": 1,
    "features": {
        "campus_load_kw": 235,
        "load_lag_1h": 240,
        "load_lag_24h": 235,
        "load_lag_168h": 230,
        "rolling_mean_24h": 238,
        "rolling_std_24h": 10,
        "load_residual_24h": -3,
        "load_zscore_24h": -0.3,
        "hour_sin": 0.5,
        "hour_cos": 0.866,
        "dow_sin": 0.782,
        "is_break": 0,
        "temperature_c": 24,
        "gu_share": 0.4,
        "science_share": 0.35,
        "engineering_share": 0.25,
    },
}

ANOMALY_BAD = {
    "building_id": 0,
    "features": {k: 0 if k != "gu_share" and k != "science_share" and k != "engineering_share" else 1
                 for k in ANOMALY_NORMAL["features"]},
}


def get(path: str) -> dict:
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read())


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def render(
    *,
    method: str,
    path: str,
    summary: str,
    description: str,
    request_url: str,
    request_body: dict | None,
    response_body: dict,
    status: int = 200,
) -> str:
    req_block = ""
    if request_body is not None:
        req_block = f"""
        <div class="section">
          <div class="section-title">Request body <span class="tag">application/json</span></div>
          <pre class="code">{json.dumps(request_body, indent=2)}</pre>
        </div>"""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>{method} {path} — Smart-Eng API</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #fafafa; color: #3b4151; }}
    .topbar {{ background: #1b4965; color: #fff; padding: 10px 24px; font-size: 13px; }}
    .wrap {{ max-width: 980px; margin: 0 auto; padding: 24px; }}
    h1 {{ font-size: 28px; margin: 0 0 6px; font-weight: 600; }}
    .sub {{ color: #666; margin-bottom: 20px; line-height: 1.5; }}
    .op {{ border: 1px solid #49cc90; border-radius: 4px; overflow: hidden; background: #fff; }}
    .op-head {{ display: flex; align-items: center; gap: 12px; padding: 12px 16px;
                background: rgba(73,204,144,.1); border-bottom: 1px solid #ddd; }}
    .method {{ font-weight: 700; color: #fff; background: #49cc90; padding: 6px 14px;
               border-radius: 3px; font-size: 14px; min-width: 72px; text-align: center; }}
    .method.get {{ background: #61affe; }}
    .path {{ font-family: monospace; font-size: 16px; font-weight: 600; }}
    .summary {{ color: #666; margin-left: auto; font-size: 14px; }}
    .section {{ padding: 16px 20px; border-top: 1px solid #eee; }}
    .section-title {{ font-size: 12px; font-weight: 700; text-transform: uppercase;
                      color: #888; margin-bottom: 10px; letter-spacing: .04em; }}
    .tag {{ background: #eee; padding: 2px 8px; border-radius: 3px; font-weight: 500; }}
    .url {{ font-family: monospace; background: #f7f7f7; padding: 10px 12px; border-radius: 4px;
            border: 1px solid #e8e8e8; word-break: break-all; }}
    .resp-head {{ display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }}
    .status {{ background: #49cc90; color: #fff; font-weight: 700; padding: 4px 10px;
               border-radius: 3px; font-size: 13px; }}
    pre.code {{ background: #41444e; color: #fff; padding: 16px; border-radius: 4px;
                overflow: auto; font-size: 13px; line-height: 1.45; margin: 0; }}
    .footer {{ margin-top: 16px; font-size: 12px; color: #999; }}
  </style>
</head>
<body>
  <div class="topbar">Smart-Eng UM6P · Google Cloud Run · {BASE.replace('https://', '')}</div>
  <div class="wrap">
    <h1>Smart-Eng Energy Prediction API</h1>
    <p class="sub">LightGBM campus forecast · WAPE ~2.07% · Isolation Forest · Data drift PSI</p>
    <div class="op">
      <div class="op-head">
        <span class="method {method.lower()}">{method}</span>
        <span class="path">{path}</span>
        <span class="summary">{summary}</span>
      </div>
      <div class="section">
        <div class="section-title">Description</div>
        <div>{description}</div>
      </div>
      {req_block}
      <div class="section">
        <div class="section-title">Request URL</div>
        <div class="url">{request_url}</div>
      </div>
      <div class="section">
        <div class="section-title">Server response</div>
        <div class="resp-head"><span class="status">Code {status}</span><span>Details</span></div>
        <div class="section-title">Response body</div>
        <pre class="code">{json.dumps(response_body, indent=2)}</pre>
      </div>
    </div>
    <p class="footer">Capture pour rapport PFE — Smart-Eng digital twin UM6P Benguerir</p>
  </div>
</body>
</html>"""


def main() -> None:
    health = get("/health?validate=true")
    model_info = get("/model-info")
    predict_resp = post("/predict", PREDICT_BODY)
    anomaly_ok = post("/anomaly", ANOMALY_NORMAL)
    anomaly_bad = post("/anomaly", ANOMALY_BAD)

    overview = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>Smart-Eng API — Overview</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #fafafa; color: #3b4151; }}
    .topbar {{ background: #1b4965; color: #fff; padding: 10px 24px; font-size: 13px; }}
    .wrap {{ max-width: 980px; margin: 0 auto; padding: 28px 24px 32px; }}
    h1 {{ font-size: 30px; margin: 0 0 8px; }}
    .ver {{ color: #888; font-size: 14px; margin-bottom: 18px; }}
    .desc {{ line-height: 1.6; margin-bottom: 24px; color: #555; max-width: 820px; }}
    .badge {{ display: inline-block; background: #e8f5e9; color: #2e7d32; padding: 4px 10px;
              border-radius: 999px; font-size: 12px; font-weight: 600; margin-right: 8px; }}
    .group {{ margin-bottom: 18px; }}
    .group-title {{ font-size: 13px; font-weight: 700; text-transform: uppercase; color: #888;
                    margin-bottom: 10px; letter-spacing: .05em; }}
    .row {{ display: flex; align-items: center; gap: 12px; padding: 10px 14px; background: #fff;
            border: 1px solid #e8e8e8; border-radius: 4px; margin-bottom: 8px; }}
    .m {{ font-weight: 700; color: #fff; padding: 5px 12px; border-radius: 3px; font-size: 12px;
          min-width: 58px; text-align: center; }}
    .get {{ background: #61affe; }} .post {{ background: #49cc90; }}
    .p {{ font-family: monospace; font-size: 14px; font-weight: 600; }}
    .s {{ color: #666; font-size: 13px; margin-left: auto; }}
    .kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 20px 0 28px; }}
    .kpi {{ background: #fff; border: 1px solid #e8e8e8; border-radius: 6px; padding: 14px 16px; }}
    .kpi b {{ display: block; font-size: 22px; color: #1b4965; margin-bottom: 4px; }}
    .kpi span {{ font-size: 12px; color: #777; text-transform: uppercase; letter-spacing: .04em; }}
    .footer {{ margin-top: 20px; font-size: 12px; color: #999; }}
  </style>
</head>
<body>
  <div class="topbar">Smart-Eng UM6P · Google Cloud Run · {BASE.replace('https://', '')}</div>
  <div class="wrap">
    <h1>Smart-Eng Energy Prediction API</h1>
    <div class="ver">1.0.0 · OAS 3.1 · Production</div>
    <p class="desc">
      Predicts hourly campus load for the UM6P Benguerir digital twin
      (<strong>LightGBM</strong>, WAPE ~2.07%, outage-filtered timeline).
      Serves forecast, anomaly detection (Isolation Forest) and data-drift monitoring (PSI).
    </p>
    <div>
      <span class="badge">Cloud Run</span>
      <span class="badge">LightGBM</span>
      <span class="badge">MLOps</span>
    </div>
    <div class="kpis">
      <div class="kpi"><b>{model_info['name']}</b><span>Forecast model</span></div>
      <div class="kpi"><b>{model_info['n_features']}</b><span>Features</span></div>
      <div class="kpi"><b>{predict_resp['predicted_kwh']:.1f} kW</b><span>Sample prediction</span></div>
    </div>
    <div class="group">
      <div class="group-title">Monitoring</div>
      <div class="row"><span class="m get">GET</span><span class="p">/health</span><span class="s">Health + optional validate</span></div>
      <div class="row"><span class="m get">GET</span><span class="p">/model-info</span><span class="s">Active model metadata</span></div>
      <div class="row"><span class="m get">GET</span><span class="p">/drift</span><span class="s">PSI data drift status</span></div>
      <div class="row"><span class="m get">GET</span><span class="p">/metrics</span><span class="s">Prometheus scrape</span></div>
    </div>
    <div class="group">
      <div class="group-title">Prediction</div>
      <div class="row"><span class="m post">POST</span><span class="p">/predict</span><span class="s">Hourly campus load forecast</span></div>
      <div class="row"><span class="m post">POST</span><span class="p">/predict/batch</span><span class="s">Batch forecast</span></div>
    </div>
    <div class="group">
      <div class="group-title">Anomaly</div>
      <div class="row"><span class="m post">POST</span><span class="p">/anomaly</span><span class="s">Isolation Forest detection</span></div>
    </div>
    <p class="footer">Capture pour rapport PFE — {BASE}/docs</p>
  </div>
</body>
</html>"""

    pages = [
        ("01_api_overview.html", overview),
        (
            "02_health_validate.html",
            render(
                method="GET",
                path="/health",
                summary="Health",
                description="Basic health endpoint with validate=true — runs a sample prediction.",
                request_url=f"{BASE}/health?validate=true",
                request_body=None,
                response_body=health,
            ),
        ),
        (
            "03_model_info.html",
            render(
                method="GET",
                path="/model-info",
                summary="Model Info",
                description="Returns the active forecast model bundled in the Cloud Run image.",
                request_url=f"{BASE}/model-info",
                request_body=None,
                response_body=model_info,
            ),
        ),
        (
            "04_predict_realistic.html",
            render(
                method="POST",
                path="/predict",
                summary="Predict",
                description="Hourly campus load forecast (UM6P features, realistic operating point).",
                request_url=f"{BASE}/predict",
                request_body=PREDICT_BODY,
                response_body=predict_resp,
            ),
        ),
        (
            "05_anomaly_normal.html",
            render(
                method="POST",
                path="/anomaly",
                summary="Detect Anomaly",
                description="Isolation Forest — normal campus load hour (~235 kW).",
                request_url=f"{BASE}/anomaly",
                request_body=ANOMALY_NORMAL,
                response_body=anomaly_ok,
            ),
        ),
        (
            "06_anomaly_detected.html",
            render(
                method="POST",
                path="/anomaly",
                summary="Detect Anomaly",
                description="Isolation Forest — anomalous hour (zero load / invalid shares).",
                request_url=f"{BASE}/anomaly",
                request_body=ANOMALY_BAD,
                response_body=anomaly_bad,
            ),
        ),
    ]
    for name, html in pages:
        (OUT / name).write_text(html, encoding="utf-8")
        print("wrote", name)


if __name__ == "__main__":
    main()

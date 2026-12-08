#!/usr/bin/env python3
"""Regenerate the 6 CAMPUS Omega pipeline diagrams as clean Azure/GCP-style
architecture diagrams (grouped zones + official service icons) rendered to PNG
via headless Chrome. Icons are INLINE SVG (real Simple Icons logos for tools,
GCP-style tiles for Google Cloud services) so they always render visibly.

Honest status system preserved (AGENTS.md):
  op=Operationnel #006E46 | opt=Optionnel #E8A400 | scaffold=Scaffold #94A3B8
  roadmap=Roadmap #64748B (dashed) | non_impl=Non impl. #C0392B
"""
from __future__ import annotations
import re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).parent
ICON_DIR = HERE / "icons"
SCALE = 2

STATUS = {
    "op": ("#006E46", "Operationnel"),
    "opt": ("#E8A400", "Optionnel"),
    "scaffold": ("#94A3B8", "Scaffold"),
    "roadmap": ("#64748B", "Roadmap"),
    "non_impl": ("#C0392B", "Non impl."),
}

# ------------------------------------------------------------------ icons
def _load_simple() -> dict:
    icons = {}
    for p in ICON_DIR.glob("*.svg"):
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"<svg ", '<svg width="34" height="34" ', t, count=1)
        icons[p.stem] = t
    return icons

def _hand(inner: str) -> str:
    return ('<svg width="34" height="34" viewBox="0 0 24 24" '
            'xmlns="http://www.w3.org/2000/svg">' + inner + "</svg>")

def _gcp(color: str, inner: str) -> str:
    return ('<svg width="48" height="48" viewBox="0 0 24 24" '
            'xmlns="http://www.w3.org/2000/svg">'
            f'<rect x="1" y="1" width="22" height="22" rx="5.5" fill="{color}"/>'
            f'{inner}</svg>')

HAND = {
    "sensor": _hand('<rect x="5" y="7" width="14" height="10" rx="2" fill="none" stroke="#005293" stroke-width="1.8"/><circle cx="12" cy="12" r="2.3" fill="#005293"/><path d="M8 4v3M16 4v3M8 17v3M16 17v3" stroke="#005293" stroke-width="1.8"/>'),
    "entsoe": _hand('<path d="M13 3l-7 10h5l-1 8 8-11h-5z" fill="#E8A400"/>'),
    "delta": _hand('<path d="M12 3.5L3.5 20h17z" fill="none" stroke="#0E7CC0" stroke-width="1.7" stroke-linejoin="round"/><path d="M12 9l-4.2 8.5h8.4z" fill="#0E7CC0"/>'),
    "feature": _hand('<path d="M12 4l1.9 4.1 4.5.4-3.4 3 1 4.4L12 15.6 7.4 15.9l1-4.4-3.4-3 4.5-.4z" fill="#7C3AED"/>'),
    "chart": _hand('<path d="M4 5v14h16" fill="none" stroke="#334155" stroke-width="1.7" stroke-linecap="round"/><path d="M6 15l4-4 3 2 5-7" fill="none" stroke="#E6522C" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'),
    "brain": _hand('<circle cx="12" cy="6" r="2.3" fill="#006E46"/><circle cx="6" cy="16.5" r="2.3" fill="#006E46"/><circle cx="18" cy="16.5" r="2.3" fill="#006E46"/><path d="M12 8.3l-5 7M12 8.3l5 7M6.3 16.5h11.4" stroke="#006E46" stroke-width="1.5"/>'),
    "shield": _hand('<path d="M12 3l7 3v5.5c0 4.2-3 6.9-7 8.2-4-1.3-7-4-7-8.2V6z" fill="none" stroke="#C0392B" stroke-width="1.8" stroke-linejoin="round"/><path d="M8.8 12l2.2 2.2 4.2-4.4" fill="none" stroke="#C0392B" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'),
    "vector": _hand(''.join(f'<circle cx="{cx}" cy="{cy}" r="1.7" fill="#76B900"/>' for cx in (7,12,17) for cy in (7,12,17))),
    "rank": _hand('<rect x="5" y="6" width="13" height="3.1" rx="1.3" fill="#F59E0B"/><rect x="5" y="10.5" width="9.5" height="3.1" rx="1.3" fill="#F59E0B"/><rect x="5" y="15" width="6" height="3.1" rx="1.3" fill="#F59E0B"/>'),
    "powerbi": _hand('<rect x="5" y="12" width="3.4" height="7" rx="1" fill="#F2C811" stroke="#B7960A" stroke-width=".7"/><rect x="10.3" y="8" width="3.4" height="11" rx="1" fill="#F2C811" stroke="#B7960A" stroke-width=".7"/><rect x="15.6" y="4" width="3.4" height="15" rx="1" fill="#F2C811" stroke="#B7960A" stroke-width=".7"/>'),
    "weather": _hand('<circle cx="9" cy="8.5" r="3" fill="none" stroke="#F59E0B" stroke-width="1.6"/><path d="M9 2.7v1.6M9 12.7v1.6M2.7 8.5h1.6M13.7 8.5h1.6M4.8 4.3l1.1 1.1M12.1 11.6l1.1 1.1M13.2 4.3l-1.1 1.1M5.9 11.6l-1.1 1.1" stroke="#F59E0B" stroke-width="1.4" stroke-linecap="round"/><path d="M10 18.5h6.2a2.6 2.6 0 0 0 .2-5.2 3.6 3.6 0 0 0-6.9-1A2.7 2.7 0 0 0 10 18.5z" fill="#38BDF8"/>'),
    "dataset": _hand('<path d="M7 3.5h6l5 5V20.5H7z" fill="none" stroke="#475569" stroke-width="1.7" stroke-linejoin="round"/><path d="M13 3.5V8.5h5" fill="none" stroke="#475569" stroke-width="1.7" stroke-linejoin="round"/><path d="M9.5 12.5h5M9.5 15.5h5M9.5 9.5h2.5" stroke="#475569" stroke-width="1.4" stroke-linecap="round"/>'),
    "config": _hand('<circle cx="12" cy="12" r="3" fill="none" stroke="#64748B" stroke-width="1.7"/><path d="M12 4v2.6M12 17.4V20M4 12h2.6M17.4 12H20M6.3 6.3l1.9 1.9M15.8 15.8l1.9 1.9M17.7 6.3l-1.9 1.9M8.2 15.8l-1.9 1.9" stroke="#64748B" stroke-width="1.6" stroke-linecap="round"/>'),
}

GCP = {
    "gcp_storage": _gcp("#4285F4", '<path d="M6 7.2c0-1.2 2.7-2 6-2s6 .8 6 2v9.6c0 1.2-2.7 2-6 2s-6-.8-6-2z" fill="none" stroke="#fff" stroke-width="1.6"/><path d="M6 7.2c0 1.2 2.7 2 6 2s6-.8 6-2" fill="none" stroke="#fff" stroke-width="1.6"/><path d="M9 13.5h6" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/>'),
    "gcp_pubsub": _gcp("#34A853", '<rect x="5" y="7" width="14" height="10" rx="1.6" fill="none" stroke="#fff" stroke-width="1.6"/><path d="M5.6 8l6.4 5 6.4-5" fill="none" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/>'),
    "gcp_run": _gcp("#EA4335", '<circle cx="12" cy="12" r="8" fill="none" stroke="#fff" stroke-width="1.5"/><path d="M10 8.2v7.6l6-3.8z" fill="#fff"/>'),
    "gcp_dataproc": _gcp("#4285F4", '<path d="M8 8h8M8 16h8M8 8v8M16 8v8" stroke="#fff" stroke-width="1.3"/><circle cx="8" cy="8" r="2.1" fill="#fff"/><circle cx="16" cy="8" r="2.1" fill="#fff"/><circle cx="8" cy="16" r="2.1" fill="#fff"/><circle cx="16" cy="16" r="2.1" fill="#fff"/>'),
    "gcp_build": _gcp("#FBBC04", '<circle cx="12" cy="12" r="3.1" fill="none" stroke="#fff" stroke-width="1.7"/><path d="M12 4.2v2.7M12 17.1v2.7M4.2 12h2.7M17.1 12h2.7M6.5 6.5l1.9 1.9M15.6 15.6l1.9 1.9M17.5 6.5l-1.9 1.9M8.4 15.6l-1.9 1.9" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/>'),
    "gcp_registry": _gcp("#34A853", '<path d="M12 3.5l7.5 4.3v8.4L12 20.5 4.5 16.2V7.8z" fill="none" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/><path d="M4.5 7.8L12 12.1l7.5-4.3M12 12.1v8.4" fill="none" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/>'),
    "gcp_generic": _gcp("#4285F4", '<path d="M8 16.5h8.2a3 3 0 0 0 .3-6 4.6 4.6 0 0 0-8.9-1.4A3.4 3.4 0 0 0 8 16.5z" fill="#fff"/>'),
}

ICONS = {}
ICONS.update({k: (v, False) for k, v in _load_simple().items()})
ICONS.update({k: (v, False) for k, v in HAND.items()})
ICONS.update({k: (v, True) for k, v in GCP.items()})

MATCHERS = [
    (["power bi", "powerbi", ".pbix", "campus_energy"], "powerbi"),
    (["um6p_preprocessing", "preprocessing", "dq_checks", "pandas"], "pandas"),
    (["pyspark", "gold_aggregate", "spark"], "apachespark"),
    (["mlflow"], "mlflow"),
    (["batch_medallion", "upload_to_gcs", "telemetry_loop", "bronze_ingest",
      "silver_transform", "build_um6p_gold", "export_um6p_dataset", "workflow",
      "medallion_pipeline", "--step", ".py"], "python"),
    (["cloud run", "smart-eng-api https"], "gcp_run"),
    (["artifact registry"], "gcp_registry"),
    (["cloud build"], "gcp_build"),
    (["dataproc"], "gcp_dataproc"),
    (["pub/sub", "pubsub", "raw_consumption", "raw_weather"], "gcp_pubsub"),
    (["gcs", "gs://", "bucket"], "gcp_storage"),
    (["europe-west1", "gcloud", "cloud logging"], "gcp_generic"),
    (["kafka"], "apachekafka"),
    (["emqx", "mqtt"], "eclipsemosquitto"),
    (["compteur", "capteur", "sensor", "iot"], "sensor"),
    (["entso"], "entsoe"),
    (["delta"], "delta"),
    (["minio"], "minio"),
    (["redis"], "redis"),
    (["postgres"], "postgresql"),
    (["prometheus"], "prometheus"),
    (["grafana"], "grafana"),
    (["drift", "psi"], "chart"),
    (["gitlab", "ci/cd"], "gitlab"),
    (["terraform"], "terraform"),
    (["docker", "stack locale"], "docker"),
    (["kubernetes", "k8s"], "kubernetes"),
    (["langgraph", "agents", "brain"], "brain"),
    (["nemotron"], "vector"),
    (["minilm", "huggingface", "embed"], "huggingface"),
    (["flashrank"], "rank"),
    (["knowledgestore", "knowledge store", "in-memory"], "brain"),
    (["notion"], "notion"),
    (["safety"], "shield"),
    (["feast"], "feature"),
    (["react", "command center"], "react"),
    (["graphql"], "graphql"),
    (["fastapi", "serving", "predict", "anomaly", "api :8000"], "fastapi"),
    (["train", "forecast", "lightgbm", "isolation", "scikit"], "scikitlearn"),
    (["open-meteo", "meteo", "weather"], "weather"),
    (["env", "config", "credential", "google_application", "operational_start",
      "model_kind"], "config"),
]

def pick_icon(name: str, sub: str = "") -> str:
    t = (name + " " + sub).lower()
    for keys, key in MATCHERS:
        if any(k in t for k in keys):
            return key
    return "dataset"

# ------------------------------------------------------------------ html
def n(name, status, sub=""):
    return (name, status, sub)

def z(title, kind, cols, nodes, cloud=False):
    return {"title": title, "kind": kind, "cols": cols, "nodes": nodes, "cloud": cloud}

_NCOUNT = [0]

def node_html(node):
    _NCOUNT[0] += 1
    name, status, sub = node
    key = pick_icon(name, sub)
    svg, own = ICONS[key]
    color, _ = STATUS[status]
    rm = " rm" if status == "roadmap" else ""
    fill = "#FFFFFF" if status == "roadmap" else color
    tile = "tile own" if own else "tile"
    subhtml = f'<div class="sub">{sub}</div>' if sub else ""
    dot = f'<span class="dot" style="background:{fill};border:2px solid {color}"></span>'
    return (f'<div class="node{rm}">{dot}<div class="{tile}">{svg}</div>'
            f'<div class="nm">{name}</div>{subhtml}</div>')

TINT = {"blue": ("#EEF4FB", "#CBD9E8", "#1D4E79"),
        "green": ("#EDF7F1", "#C6E3D2", "#17603F")}

def zone_html(zone):
    zf, zb, zc = TINT[zone["kind"]]
    cloud = " cloud" if zone["cloud"] else ""
    cl = '<span class="cl">&#9729;</span>' if zone["cloud"] else ""
    grid = (f'<div class="grid" style="grid-template-columns:repeat({zone["cols"]},132px)">'
            + "".join(node_html(x) for x in zone["nodes"]) + "</div>")
    return (f'<div class="zone{cloud}" style="--zf:{zf};--zb:{zb};--zc:{zc}">'
            f'<div class="zt">{cl}{zone["title"]}</div>{grid}</div>')

HCHEV = ('<svg width="42" height="22" viewBox="0 0 42 22"><line x1="0" y1="11" '
         'x2="34" y2="11" stroke="#9AA7B6" stroke-width="2"/><path d="M32 4 L41 11 '
         'L32 18" fill="none" stroke="#9AA7B6" stroke-width="2" stroke-linejoin="round"/></svg>')
DCHEV = ('<svg width="24" height="30" viewBox="0 0 24 30"><line x1="12" y1="0" x2="12" '
         'y2="21" stroke="#9AA7B6" stroke-width="2"/><path d="M5 19 L12 29 L19 19" '
         'fill="none" stroke="#9AA7B6" stroke-width="2" stroke-linejoin="round"/></svg>')

def harrow(label=""):
    al = f'<span class="al">{label}</span>' if label else ""
    return f'<div class="harrow">{al}{HCHEV}</div>'

def down(label=""):
    al = f'<span class="al">{label}</span>' if label else ""
    return f'<div class="down">{DCHEV}{al}</div>'

def zones_row(zones, labels=None, arrows=True):
    parts = ['<div class="band">']
    for i, zn in enumerate(zones):
        parts.append(zone_html(zn))
        if i < len(zones) - 1:
            if arrows:
                lab = labels[i] if labels and i < len(labels) else ""
                parts.append(harrow(lab))
            else:
                parts.append('<div class="hsp"></div>')
    parts.append("</div>")
    return "".join(parts)

def zones_col(zones, labels=None):
    parts = ['<div class="vband">']
    for i, zn in enumerate(zones):
        parts.append(zone_html(zn))
        if i < len(zones) - 1:
            parts.append(down(labels[i] if labels else ""))
    parts.append("</div>")
    return "".join(parts)

def legend_html(keys):
    chips = "".join(
        f'<div class="li"><span class="d" style="background:{STATUS[k][0]}"></span>'
        f'{STATUS[k][1]}</div>' for k in keys)
    return ('<div class="legend"><span class="ttl">Legende statut</span>' + chips +
            '<div class="li"><span style="color:#9AA7B6;font-size:16px;font-weight:700">'
            '&#8594;</span>Flux principal</div></div>')

CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
html,body { background:#fff; font-family:"Segoe UI","Helvetica Neue",Arial,sans-serif;
  color:#1a1a1a; -webkit-font-smoothing:antialiased; }
.stage { width:__W__px; margin:0 auto; padding:34px 42px 30px; background:#fff; }
.hdr { display:flex; align-items:center; justify-content:space-between;
  background:linear-gradient(90deg,#005293,#00406f); border-radius:12px;
  padding:16px 28px; box-shadow:0 6px 20px rgba(0,0,0,.10); margin-bottom:26px; }
.hdr .t { font-size:22px; font-weight:800; color:#fff; letter-spacing:.3px; }
.hdr .s { font-size:14px; font-weight:700; color:#DCEBFA; }
.band { display:flex; align-items:stretch; justify-content:center; margin:0 auto; }
.vband { display:flex; flex-direction:column; align-items:center; }
.zone { border:1.6px solid var(--zb); background:var(--zf); border-radius:16px;
  padding:12px 16px 16px; display:flex; flex-direction:column; width:fit-content; }
.zone.cloud { border-style:dashed; background:#F4F8FD; }
.zone .zt { font-size:13px; font-weight:800; color:var(--zc); margin-bottom:12px;
  letter-spacing:.2px; display:flex; align-items:center; gap:7px; }
.zone .zt .cl { font-size:16px; }
.grid { display:grid; gap:12px; justify-content:center; }
.node { background:#fff; border:1px solid #E4E8EE; border-radius:12px;
  padding:12px 8px 10px; display:flex; flex-direction:column; align-items:center;
  text-align:center; box-shadow:0 3px 10px rgba(15,23,42,.07); position:relative;
  width:132px; }
.node.rm { border-style:dashed; border-color:#94A3B8; }
.tile { width:54px; height:54px; border-radius:13px; display:flex; align-items:center;
  justify-content:center; background:#fff; border:1px solid #EAEEF3;
  box-shadow:0 2px 6px rgba(15,23,42,.06); margin-bottom:9px; }
.tile.own { border:none; box-shadow:0 3px 8px rgba(15,23,42,.20); background:none; }
.tile svg { display:block; }
.nm { font-size:11.5px; font-weight:700; color:#1E293B; line-height:1.2; }
.sub { font-size:9.5px; color:#64748B; margin-top:2px;
  font-family:Consolas,"Courier New",monospace; }
.dot { position:absolute; top:9px; right:9px; width:11px; height:11px;
  border-radius:50%; box-shadow:0 0 0 2px #fff; }
.harrow { display:flex; flex-direction:column; align-items:center; justify-content:center;
  width:60px; flex:0 0 60px; }
.harrow .al { font-size:10px; font-weight:700; color:#005293; margin-bottom:4px;
  white-space:nowrap; }
.hsp { width:30px; }
.down { display:flex; align-items:center; justify-content:center; gap:12px; padding:5px 0; }
.down .al { font-size:11.5px; font-weight:700; color:#005293; }
.vsp { height:22px; }
.legend { display:flex; flex-wrap:wrap; align-items:center; gap:18px; margin-top:22px;
  padding:12px 20px; border:1px solid #E2E8F0; border-radius:12px; background:#F8FAFC; }
.legend .ttl { font-size:11.5px; font-weight:800; color:#005293; margin-right:2px; }
.legend .li { display:flex; align-items:center; gap:7px; font-size:11.5px;
  color:#334155; font-weight:600; }
.legend .d { width:12px; height:12px; border-radius:50%; }
.foot { margin-top:14px; font-size:11.5px; color:#64748B; font-style:italic; line-height:1.5; }
"""

FOOT = ("Jumeau numerique : profils ASHRAE cycles + meteo reelle de Benguerir "
        "&mdash; il ne s'agit pas de compteurs campus temps reel. "
        "Statuts honnetes conformes a AGENTS.md.")

def page(d):
    css = CSS.replace("__W__", str(d["width"]))
    return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8"><style>{css}'
            f'</style></head><body><div class="stage">'
            f'<div class="hdr"><div class="t">{d["title"]}</div>'
            f'<div class="s">CAMPUS &#937; &middot; PFE UM6P</div></div>'
            f'{d["body"]}{legend_html(d["legend"])}'
            f'<div class="foot">{FOOT}</div></div></body></html>')

# ------------------------------------------------------------------ diagrams
def d_arch():
    band = zones_row([
        z("1 &middot; Ingestion telemetrie", "blue", 2, [
            n("Compteurs IoT jumeau", "op", "Replay"), n("EMQX &mdash; MQTT", "op"),
            n("ENTSO-E &mdash; A65", "opt"), n("Kafka", "op"),
            n("PySpark streaming", "roadmap")]),
        z("2 &middot; Medallion lakehouse", "green", 2, [
            n("Delta Lake", "scaffold"), n("MinIO &mdash; S3", "op"),
            n("Gold Parquet", "op"), n("Feast", "scaffold"),
            n("Redis online", "opt"), n("PostgreSQL MLflow", "op")]),
        z("3 &middot; MLOps &amp; suivi", "blue", 2, [
            n("Entrainement", "op", "WAPE 2,07%"), n("LightGBM prevision", "op"),
            n("Isolation Forest", "op"), n("MLflow Production", "op"),
            n("PSI drift", "op"), n("GitLab CI/CD", "op")]),
        z("4 &middot; Agentic Brain", "green", 2, [
            n("LangGraph 6 agents", "op"), n("MiniLM local", "op"),
            n("FlashRank", "op"), n("Nemotron embed", "opt"),
            n("KnowledgeStore", "op"), n("Notion RAG", "non_impl"),
            n("Safety NIM", "opt"), n("Brain API :8091", "op")]),
        z("5 &middot; Serving &amp; frontends", "blue", 2, [
            n("FastAPI local", "op"), n("GraphQL", "roadmap"),
            n("Command Center", "op", ":5173"), n("Power BI Desktop", "op"),
            n("Prometheus", "op"), n("Grafana", "op")]),
    ], labels=["stream", "features", "context", "APIs"])
    gcp = zones_row([
        z("6 &middot; GCP europe-west1 (optionnel)", "green", 3, [
            n("GCS Raw", "opt"), n("GCS Delta", "opt"), n("Pub/Sub ingest", "opt"),
            n("Cloud Build", "opt"), n("Artifact Registry", "opt"),
            n("Cloud Run API", "opt")], cloud=True)])
    body = band + down("GitLab CI/CD &rarr; deploy (optionnel)") + gcp
    return {"title": "Architecture globale executive", "width": 1940, "body": body,
            "legend": ["op", "opt", "scaffold", "roadmap", "non_impl"]}

def d_phase1():
    a = zones_row([
        z("1 &middot; Sources &mdash; Jumeau", "blue", 2, [
            n("ASHRAE GEPIII", "op"), n("Open-Meteo", "op"),
            n("MQTT replay 22 salles", "op"), n("digital_twin.json", "op"),
            n("timeline 17 544 h", "op"), n("weather_benguerir.csv", "op")]),
        z("2 &middot; Ingestion IoT", "green", 2, [
            n("EMQX :1883", "op"), n("Kafka :9092", "op"),
            n("Kafka UI :8080", "op"), n("telemetry_loop", "op", "replay")]),
        z("3 &middot; ETL local Medallion", "blue", 2, [
            n("workflow.py CLI", "op"), n("PySpark jobs", "roadmap"),
            n("build_um6p_gold.py", "op"), n("MinIO :9000", "op")]),
        z("4 &middot; Gold features-v1", "green", 1, [
            n("um6p_gold_features", "op", ".parquet"), n("manifest 13 993", "op"),
            n("23 features", "op")]),
    ], labels=["MQTT", "stream", "Gold"])
    b = zones_row([
        z("5 &middot; MLOps &amp; serving", "blue", 2, [
            n("train_um6p_forecast", "op"), n("MLflow :5000", "op"),
            n("smart-eng-api :8000", "op"), n("GET /drift PSI", "op")]),
        z("6 &middot; Visualisation &amp; decideur", "green", 3, [
            n("Grafana :3000", "op"), n("Prometheus :9090", "op"),
            n("campus_energy_CLEAN", "op", ".pbix"),
            n("Command Center", "op", ":5173"), n("PFE Brain", "op", ":8091")]),
    ], labels=["prod"])
    body = a + down("features") + b
    return {"title": "Phase 1 &mdash; Prototype local (jury offline)", "width": 1560,
            "body": body, "legend": ["op", "opt", "scaffold", "roadmap"]}

def d_phase2():
    a = zones_row([
        z("1 &middot; Sources &rarr; Bronze", "blue", 2, [
            n("data/ CSV jumeau", "op"), n("upload_to_gcs.py", "opt"),
            n("GCS RAW", "opt"), n("gs://&hellip;/ashrae/", "opt")], cloud=True),
        z("2 &middot; Streaming Pub/Sub", "green", 1, [
            n("raw_consumption", "opt"), n("raw_weather", "opt"),
            n("pubsub_producer", "opt")], cloud=True),
        z("3 &middot; ETL cloud Medallion", "blue", 2, [
            n("batch_medallion_gcs", "opt"), n("workflow_cloud.py", "opt"),
            n("GCS DELTA", "opt"), n("gold/hourly_features", "opt")], cloud=True),
        z("4 &middot; CI/CD GitLab &rarr; GCP", "green", 2, [
            n(".gitlab-ci.yml", "op"), n("Cloud Build", "opt"),
            n("Artifact Registry", "opt"), n("terraform/main.tf", "opt")]),
    ], labels=["upload", "Pub/Sub", "CI"])
    b = zones_row([
        z("5 &middot; Serving europe-west1", "blue", 2, [
            n("smart-eng-api HTTPS", "opt"), n("/predict /anomaly", "opt"),
            n("MODEL_KIND=um6p", "opt")], cloud=True),
        z("6 &middot; Consommation cloud", "green", 2, [
            n("Cloud Logging", "opt"), n("Power BI export CSV", "op"),
            n("Stack locale jury", "op"), n("Meme Dockerfile", "op")]),
    ], labels=["deploy"])
    body = a + down("deploy (optionnel)") + b
    return {"title": "Phase 2 &mdash; Cloud natif GCP (europe-west1)", "width": 1560,
            "body": body, "legend": ["op", "opt", "roadmap"]}

def d_etl_local():
    body = zones_col([
        z("Sources &mdash; data/", "blue", 4, [
            n("timeline 17 544 h", "op"), n("weather_benguerir.csv", "op"),
            n("um6p_digital_twin.json", "op"), n("leak.feather ASHRAE", "op")]),
        z("Bronze &mdash; Landing append-only", "blue", 4, [
            n("bronze_ingest.py", "roadmap"), n("MinIO CSV/JSON", "op"),
            n("Payloads MQTT/Kafka", "op"), n("Tracabilite ASHRAE", "op", "+ Open-Meteo")]),
        z("Silver &mdash; Nettoyage &amp; Data Quality", "green", 5, [
            n("silver_transform.py", "roadmap"), n("dq_checks.py", "op"),
            n("um6p_preprocessing", "op"), n("operational_start", "op", "2024-05-15"),
            n("Delta intermediaire", "scaffold")]),
        z("Gold &mdash; Features ML &amp; KPIs", "green", 4, [
            n("build_um6p_gold.py", "op"), n("gold_aggregate.py", "roadmap"),
            n("um6p_gold_features", "op", ".parquet"), n("um6p_gold_manifest", "op", "v1")]),
        z("Orchestration &amp; Publication", "blue", 4, [
            n("workflow.py", "op"), n("medallion_pipeline", "op"),
            n("MLflow runs", "op"), n("export_powerbi_data", "op")]),
        z("Consommateurs aval", "green", 3, [
            n("train_um6p_forecast", "op"), n("FastAPI serving", "op"),
            n("Power BI sample CSV", "op")]),
    ], labels=["Bronze", "Silver", "Gold", "Publication", "Consommateurs"])
    return {"title": "ETL local &mdash; Medallion Bronze / Silver / Gold", "width": 1080,
            "body": body, "legend": ["op", "opt", "scaffold", "roadmap"]}

def d_etl_gcp():
    body = zones_col([
        z("Auth &amp; Config GCP", "blue", 4, [
            n("gcloud auth login", "opt"), n("gcp.env.example", "op"),
            n("GOOGLE_APPLICATION_", "opt", "CREDENTIALS"), n("europe-west1", "opt")], cloud=True),
        z("Bronze &mdash; GCS RAW", "blue", 4, [
            n("upload_to_gcs.py", "opt"), n("GCS_RAW_BUCKET", "opt"),
            n("ashrae/ CSV landing", "opt"), n("Pub/Sub &rarr; archive", "opt")], cloud=True),
        z("Silver &mdash; Typage &amp; Data Quality", "green", 4, [
            n("batch_medallion_gcs", "opt"), n("GCS_DELTA_BUCKET", "opt"),
            n("silver/ Parquet", "opt"), n("Dataproc Serverless", "roadmap")], cloud=True),
        z("Gold &mdash; Features analytiques", "green", 3, [
            n("gold/hourly_features", "opt"), n("um6p-features-v1", "op", "aligne"),
            n("MLflow local train", "op")], cloud=True),
        z("Orchestration &mdash; workflow_cloud.py", "blue", 4, [
            n("--step upload", "opt"), n("--step medallion", "opt"),
            n("--step deploy-api", "opt"), n("--step all", "opt")]),
        z("Miroir &amp; Consommateurs", "green", 4, [
            n("MinIO local", "op"), n("workflow.py local", "op"),
            n("Cloud Run smart-eng", "opt"), n("Power BI exports", "op")]),
    ], labels=["Bronze", "Silver", "Gold", "Orchestration", "Miroir"])
    return {"title": "ETL cloud GCP &mdash; Medallion GCS", "width": 1080,
            "body": body, "legend": ["op", "opt", "roadmap"]}

def d_sources():
    root = zones_row([z("PFE_IDEA/ &mdash; Monorepo CAMPUS &#937;", "blue", 1, [
        n("data/ &mdash; source partagee", "op")])])
    b1 = zones_row([
        z("Jumeau numerique &mdash; Benguerir", "blue", 2, [
            n("um6p_digital_twin.json", "op"), n("timeline 17 544 h", "op"),
            n("weather_benguerir", "op"), n("DATA_LOGIC.md", "op")]),
        z("Sources ASHRAE &mdash; profils de charge", "blue", 2, [
            n("leak.feather 431 bat.", "op"), n("ashrae-energy-pred.zip", "op"),
            n("train.csv", "op"), n("site15-cornell/", "op"),
            n("ucb-leakage-site-4/", "op"), n("kaggle_kernel_output/", "op")]),
    ], arrows=False)
    b2 = zones_row([
        z("Datasets auxiliaires &mdash; EDA", "green", 2, [
            n("asu-buildings-energy/", "op"), n("site0.pkl / site1.pkl", "op"),
            n("building_metadata.csv", "op")]),
        z("powerbi_exports/ &mdash; snapshots API", "green", 2, [
            n("um6p_gold_sample.csv", "op"), n("gold_sample_manifest", "op"),
            n("mlflow_runs.csv", "op"), n("drift_features.csv", "op"),
            n("api_prometheus_metrics", "op"), n("export_manifest.json", "op")]),
    ], arrows=False)
    b3 = zones_row([
        z("Cible Gold &mdash; artifacts/", "green", 2, [
            n("um6p_gold_features", "op", ".parquet"),
            n("manifest 13 993 lignes", "op"), n("um6p-features-v1", "op", "23 features")]),
        z("Scripts &mdash; iot-edge &amp; scripts/", "blue", 2, [
            n("export_um6p_dataset.py", "op"), n("build_um6p_gold.py", "op"),
            n("export_powerbi_data.py", "op")]),
    ], arrows=False)
    body = root + down("") + b1 + '<div class="vsp"></div>' + b2 + '<div class="vsp"></div>' + b3
    return {"title": "Organisation des sources de donnees &mdash; data/", "width": 1000,
            "body": body, "legend": ["op"]}

OUTPUTS = [
    ("_pipe_architecture-globale.html", "architecture-globale.png", d_arch),
    ("_pipe_phase1-prototype-local.html", "phase1-prototype-local.png", d_phase1),
    ("_pipe_phase2-gcp-cloud.html", "phase2-gcp-cloud.png", d_phase2),
    ("_pipe_etl-local-medallion.html", "etl-local-medallion.png", d_etl_local),
    ("_pipe_etl-gcp-medallion.html", "etl-gcp-medallion.png", d_etl_gcp),
    ("_pipe_sources-data-organisation.html", "sources-data-organisation.png", d_sources),
]

# ------------------------------------------------------------------ render
def find_chrome():
    import os
    cands = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for c in cands:
        if Path(c).exists():
            return c
    raise SystemExit("Chrome/Edge not found")

def render(chrome, html_path, png_path, width):
    url = html_path.resolve().as_uri()
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-sandbox",
                    f"--screenshot={png_path}", f"--window-size={width},2800",
                    "--default-background-color=FFFFFFFF", "--hide-scrollbars",
                    f"--force-device-scale-factor={SCALE}", url],
                   check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def autocrop(png_path):
    img = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", img.size, (255, 255, 255))
    bbox = ImageChops.difference(img, bg).getbbox()
    if bbox:
        pad = 26 * SCALE
        l, t, r, b = bbox
        l = max(0, l - pad); t = max(0, t - pad)
        r = min(img.width, r + pad); b = min(img.height, b + pad)
        img = img.crop((l, t, r, b))
    img.save(png_path)
    return img

def verify(img, n_nodes):
    try:
        import numpy as np
        a = np.asarray(img).astype(int)
        mx = a.max(2); mn = a.min(2)
        colored = int(((mx - mn) > 45).sum())
        ink = int((~((a[:, :, 0] > 244) & (a[:, :, 1] > 244) & (a[:, :, 2] > 244))).sum())
    except ImportError:
        colored = ink = 0
        for px in img.getdata():
            r, g, b = px
            if not (r > 244 and g > 244 and b > 244):
                ink += 1
            if max(r, g, b) - min(r, g, b) > 45:
                colored += 1
    total = img.width * img.height
    ratio = colored / total
    ok = colored > n_nodes * 250 and ratio > 0.006
    return ok, colored, ink, ratio

def main():
    chrome = find_chrome()
    print(f"Chrome: {chrome}\n")
    all_ok = True
    for html_name, png_name, builder in OUTPUTS:
        _NCOUNT[0] = 0
        d = builder()
        html_path = HERE / html_name
        png_path = HERE / png_name
        html_path.write_text(page(d), encoding="utf-8")
        n_nodes = _NCOUNT[0]
        render(chrome, html_path, png_path, d["width"])
        img = autocrop(png_path)
        ok, colored, ink, ratio = verify(img, n_nodes)
        all_ok = all_ok and ok
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {png_name}  {img.width}x{img.height}px  "
              f"colored={colored} ink={ink} ratio={ratio:.3f}")
    print("\nALL_OK" if all_ok else "\nSOME_FAILED")

if __name__ == "__main__":
    main()


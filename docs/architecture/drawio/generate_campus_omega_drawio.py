#!/usr/bin/env python3
"""Generate CAMPUS Ω pipeline diagrams as Draw.io (.drawio) XML files.

Design system (jury / mémoire quality):
- Branded title band per canvas (diagram name + "CAMPUS Ω · PFE UM6P").
- Grid-aligned swimlanes; UM6P blue/green alternating headers.
- Soft node fills with status-colored accent borders.
- Orthogonal rounded edges, sparse labels on key flows only.
- Clean legend (5 status levels + connection types).
Statuses are kept honest per AGENTS.md.
"""

from __future__ import annotations

import html
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Literal

Status = Literal["op", "opt", "scaffold", "roadmap", "non_impl"]

# --- UM6P palette ---------------------------------------------------------
UM6P_BLUE = "#005293"
UM6P_BLUE_STROKE = "#003D6B"
UM6P_BLUE_GRAD = "#00406F"
UM6P_GREEN = "#006E46"
UM6P_GREEN_STROKE = "#004D32"
UM6P_GREEN_GRAD = "#00563A"

INK = "#1E293B"
MUTED = "#64748B"
NODE_FILL = "#F5F8FB"

FONT = "Helvetica"

# name, dot color, dashed border?
STATUS_COLORS: dict[Status, tuple[str, str]] = {
    "op": ("#006E46", "Opérationnel"),
    "opt": ("#E8A400", "Optionnel"),
    "scaffold": ("#94A3B8", "Scaffold"),
    "roadmap": ("#64748B", "Roadmap"),
    "non_impl": ("#C0392B", "Non impl."),
}

GROUP_COLORS = {
    "blue": (UM6P_BLUE, UM6P_BLUE_GRAD, UM6P_BLUE_STROKE),
    "green": (UM6P_GREEN, UM6P_GREEN_GRAD, UM6P_GREEN_STROKE),
}

# --- Technology icons (draw.io built-in mxGraph stencils, verified to render) --
# Each maps a keyword found in a node label to a native stencil shape.
DEFAULT_ICON = "shape=mxgraph.gcp2.developer_tools;"
ICON_MATCHERS: list[tuple[tuple[str, ...], str]] = [
    (("cloud run", "cloud_run"), "shape=mxgraph.gcp2.cloud_run;"),
    (("gcs", "cloud storage", "bucket"), "shape=mxgraph.gcp2.cloud_storage;"),
    (("pub/sub", "pubsub", "pub_sub"), "shape=mxgraph.gcp2.pub_sub;"),
    (("bigquery",), "shape=mxgraph.gcp2.bigquery;"),
    (("cloud build",), "shape=mxgraph.gcp2.cloud_build;"),
    (("artifact registry", "artifact"), "shape=mxgraph.gcp2.artifact_registry;"),
    (("container registry", "registry"), "shape=mxgraph.gcp2.container_registry;"),
    (("dataproc", "pyspark", "spark"), "shape=mxgraph.gcp2.dataproc;"),
    (("power bi", "powerbi", "pbi", "data studio"), "shape=mxgraph.gcp2.data_studio;"),
    (("prometheus",), "shape=mxgraph.gcp2.stackdriver_monitoring;"),
    (("grafana", "psi", "drift", "monitoring"), "shape=mxgraph.gcp2.monitoring;"),
    (("mlflow",), "shape=mxgraph.gcp2.data_studio;"),
    (("vertex", "ai platform", "langgraph", "agent", "brain", "train", "entra",
      "forecast", "lightgbm", "nemotron", "embed", "minilm", "flashrank"),
     "shape=mxgraph.gcp2.ai_platform;"),
    (("anomal", "isolation", "safety", "security", "auth", "credential", "dlp"),
     "shape=mxgraph.gcp2.security;"),
    (("kafka", "message", "queue"), "shape=mxgraph.eip.message_channel;"),
    (("mqtt", "emqx", "iot", "compteur", "capteur", "sensor"),
     "shape=mxgraph.aws4.iot_mqtt;"),
    (("minio", "s3"), "shape=mxgraph.aws4.simple_storage_service_s3;"),
    (("postgres", "postgresql", "cloud sql", "cloud_sql"),
     "shape=mxgraph.gcp2.cloud_sql;"),
    (("redis", "qdrant", "delta", "feast", "feature", "gold", "parquet",
      "database", "dataset", "manifest", "sample", "timeline", "weather"),
     "shape=mxgraph.gcp2.data_catalog;"),
    (("fastapi", "serving", "functions", "graphql", "api"),
     "shape=mxgraph.gcp2.cloud_functions;"),
    (("command center", "react", "frontend", "portal"),
     "shape=mxgraph.networks.monitor;"),
    (("gitlab", "ci/cd", "cicd", "deploy"),
     "shape=mxgraph.gcp2.cloud_deployment_manager;"),
    (("workflow", "orchestr", "medallion", "scheduler", "step"),
     "shape=mxgraph.gcp2.cloud_scheduler;"),
    (("kubernetes", "k8s", "docker", "container"),
     "shape=mxgraph.kubernetes.icon;prIcon=pod;"),
    ((".py", "script", "transform", "aggregate", "ingest", "build", "checks",
      "export", "preprocessing"), "shape=mxgraph.gcp2.developer_tools;"),
    ((".json", ".csv", ".parquet", ".feather", ".pkl", ".zip", "metadata",
      "payload"), "shape=mxgraph.gcp2.data_catalog;"),
    (("env", "config", "region", "gcloud", "entso"), "shape=mxgraph.gcp2.cloud_apis;"),
]


def _icon_style(name: str, subtitle: str = "") -> str:
    text = (name + " " + subtitle).lower()
    for keys, stencil in ICON_MATCHERS:
        if any(k in text for k in keys):
            return stencil + "html=1;aspect=fixed;shadow=0;"
    return DEFAULT_ICON + "html=1;aspect=fixed;shadow=0;"


_cell_id = 2


def _next_id() -> str:
    global _cell_id
    cid = str(_cell_id)
    _cell_id += 1
    return cid


def _reset_ids() -> None:
    global _cell_id
    _cell_id = 2


def _badge_html(name: str, status: Status, subtitle: str = "") -> str:
    color, label = STATUS_COLORS[status]
    sub = (
        f'<div style="font-size:9px;color:{MUTED};margin-top:2px">{html.escape(subtitle)}</div>'
        if subtitle
        else ""
    )
    return (
        f'<div style="font-weight:bold;font-size:11px;color:{INK}">{html.escape(name)}</div>'
        f'<div style="color:{color};font-size:10px;margin-top:3px">&#9679; {label}</div>{sub}'
    )


def _comp_style(status: Status, fill: str = NODE_FILL, shape: str = "rect") -> str:
    """Rounded card with status accent border and left space reserved for a tech icon."""
    color, _ = STATUS_COLORS[status]
    dashed = "dashed=1;dashPattern=6 4;" if status == "roadmap" else ""
    return (
        f"rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor={fill};"
        f"strokeColor={color};strokeWidth=2;align=left;verticalAlign=middle;"
        f"spacingLeft=50;fontSize=11;fontFamily={FONT};shadow=1;{dashed}"
    )


def _group_style(kind: str, top_header: bool = False) -> str:
    """Airy, lightly tinted container: soft header, white body, no heavy gradient."""
    tint = {
        "blue": ("#EEF4FB", "#CBD9E8", "#1D4E79"),
        "green": ("#EDF7F1", "#C6E3D2", "#17603F"),
    }
    fill, stroke, fclr = tint[kind]
    orient = "horizontal=1;startSize=30;" if top_header else "horizontal=0;startSize=30;"
    return (
        f"swimlane;{orient}fillColor={fill};swimlaneFillColor=#FFFFFF;gradientColor=none;"
        f"fontColor={fclr};strokeColor={stroke};rounded=1;arcSize=3;fontStyle=1;fontSize=12;"
        f"fontFamily={FONT};shadow=0;spacingLeft=8;"
    )


def _edge_style(dashed: bool = False, color: str = "#AEBAC9") -> str:
    dash = "dashed=1;dashPattern=4 4;" if dashed else ""
    return (
        f"edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
        f"html=1;strokeColor={color};strokeWidth=1.2;endArrow=open;endFill=0;endSize=7;"
        f"fontSize=9;fontColor={MUTED};fontFamily={FONT};labelBackgroundColor=#FFFFFF;{dash}"
    )


class DiagramBuilder:
    def __init__(self, title: str, page_w: int = 1800, page_h: int = 1100) -> None:
        _reset_ids()
        self.title = title
        self.page_w = page_w
        self.page_h = page_h
        self.cells: list[dict] = []
        self._id_map: dict[str, str] = {}

    # -- title band --------------------------------------------------------
    def add_title_block(self, text: str, subtitle: str = "CAMPUS Ω · PFE UM6P") -> None:
        x, y, w, h = 40, 24, self.page_w - 80, 54
        self.cells.append(
            {
                "id": _next_id(),
                "value": "",
                "style": (
                    f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor={UM6P_BLUE};"
                    f"gradientColor={UM6P_BLUE_GRAD};strokeColor={UM6P_BLUE_STROKE};shadow=1;"
                ),
                "vertex": "1",
                "parent": "1",
                "geo": {"x": x, "y": y, "width": w, "height": h},
            }
        )
        self.cells.append(
            {
                "id": _next_id(),
                "value": f"<b style='font-size:18px;color:#FFFFFF'>{html.escape(text)}</b>",
                "style": (
                    f"text;html=1;strokeColor=none;fillColor=none;align=left;"
                    f"verticalAlign=middle;fontColor=#FFFFFF;fontFamily={FONT};"
                ),
                "vertex": "1",
                "parent": "1",
                "geo": {"x": x + 22, "y": y, "width": w - 320, "height": h},
            }
        )
        self.cells.append(
            {
                "id": _next_id(),
                "value": (
                    f"<span style='font-size:13px;font-weight:bold;color:#DCEBFA'>"
                    f"{html.escape(subtitle)}</span>"
                ),
                "style": (
                    f"text;html=1;strokeColor=none;fillColor=none;align=right;"
                    f"verticalAlign=middle;fontColor=#DCEBFA;fontFamily={FONT};"
                ),
                "vertex": "1",
                "parent": "1",
                "geo": {"x": x + w - 300, "y": y, "width": 278, "height": h},
            }
        )

    # -- groups & components ----------------------------------------------
    def add_group(
        self, key: str, label: str, kind: str, x: int, y: int, w: int, h: int, top_header: bool = False
    ) -> str:
        cid = _next_id()
        self._id_map[key] = cid
        self.cells.append(
            {
                "id": cid,
                "value": label,
                "style": _group_style(kind, top_header),
                "vertex": "1",
                "parent": "1",
                "geo": {"x": x, "y": y, "width": w, "height": h},
            }
        )
        return cid

    def add_comp(
        self,
        key: str,
        group_key: str,
        name: str,
        status: Status,
        x: int,
        y: int,
        w: int = 140,
        h: int = 96,
        subtitle: str = "",
        shape: str = "rect",
    ) -> str:
        """Icon-forward node: large tech icon on top, short caption beneath,
        subtle status dot. A transparent container keeps the canvas airy."""
        cid = _next_id()
        self._id_map[key] = cid
        parent = self._id_map[group_key]
        # transparent bounding container = clean edge endpoint, no box clutter
        self.cells.append(
            {
                "id": cid,
                "value": "",
                "style": "fillColor=none;strokeColor=none;html=1;",
                "vertex": "1",
                "parent": parent,
                "geo": {"x": x, "y": y, "width": w, "height": h},
            }
        )
        icon_sz = 50
        icon_x = (w - icon_sz) // 2
        self.cells.append(
            {
                "id": _next_id(),
                "value": "",
                "style": _icon_style(name, subtitle),
                "vertex": "1",
                "parent": cid,
                "geo": {"x": icon_x, "y": 4, "width": icon_sz, "height": icon_sz},
            }
        )
        color, _lbl = STATUS_COLORS[status]
        sub = (
            f"<div style='font-size:9px;color:{MUTED};margin-top:1px'>"
            f"{html.escape(subtitle)}</div>"
            if subtitle
            else ""
        )
        cap = (
            f"<div style='font-size:11px;color:{INK};font-weight:600;line-height:1.15'>"
            f"{html.escape(name)}</div>{sub}"
        )
        self.cells.append(
            {
                "id": _next_id(),
                "value": cap,
                "style": (
                    f"text;html=1;align=center;verticalAlign=top;whiteSpace=wrap;"
                    f"spacing=1;fontFamily={FONT};"
                ),
                "vertex": "1",
                "parent": cid,
                "geo": {"x": -10, "y": icon_sz + 8, "width": w + 20, "height": h - icon_sz - 10},
            }
        )
        # subtle status LED at the icon top-right (hollow for roadmap)
        roadmap = status == "roadmap"
        dot_style = (
            f"ellipse;html=1;fillColor={'#FFFFFF' if roadmap else color};"
            f"strokeColor={color};strokeWidth={'1.5' if roadmap else '1'};shadow=0;"
        )
        self.cells.append(
            {
                "id": _next_id(),
                "value": "",
                "style": dot_style,
                "vertex": "1",
                "parent": cid,
                "geo": {"x": icon_x + icon_sz - 5, "y": 1, "width": 11, "height": 11},
            }
        )
        return cid

    # -- column lane (vertical header on the left, grid of comps) ---------
    def add_col_lane(
        self,
        key: str,
        label: str,
        kind: str,
        x: int,
        y: int,
        comps: list[tuple],
        cols: int,
        comp_w: int = 150,
        comp_h: int = 96,
        gap_x: int = 16,
        gap_y: int = 16,
        pad_left: int = 44,
        pad_top: int = 42,
        pad_right: int = 14,
        pad_bottom: int = 14,
    ) -> tuple[int, int, int, int]:
        n = len(comps)
        rows = math.ceil(n / cols)
        lane_w = pad_left + cols * comp_w + (cols - 1) * gap_x + pad_right
        lane_h = pad_top + rows * comp_h + (rows - 1) * gap_y + pad_bottom
        self.add_group(key, label, kind, x, y, lane_w, lane_h)
        for i, comp in enumerate(comps):
            ck, cn, cs = comp[0], comp[1], comp[2]
            sub = comp[3] if len(comp) > 3 else ""
            shp = comp[4] if len(comp) > 4 else "rect"
            r, c = divmod(i, cols)
            cx = pad_left + c * (comp_w + gap_x)
            cy = pad_top + r * (comp_h + gap_y)
            self.add_comp(ck, key, cn, cs, cx, cy, comp_w, comp_h, sub, shp)
        return x, y, lane_w, lane_h

    # -- row lane (top header, fixed width, comps centered per row) -------
    def add_row_lane(
        self,
        key: str,
        label: str,
        kind: str,
        x: int,
        y: int,
        w: int,
        comps: list[tuple],
        cols: int,
        comp_w: int = 185,
        comp_h: int = 96,
        gap_y: int = 16,
        pad_top: int = 40,
        pad_bottom: int = 16,
    ) -> tuple[int, int, int, int]:
        n = len(comps)
        rows = math.ceil(n / cols)
        lane_h = pad_top + rows * comp_h + (rows - 1) * gap_y + pad_bottom
        self.add_group(key, label, kind, x, y, w, lane_h, top_header=True)
        pad_side = 20
        avail = w - 2 * pad_side
        gap_x = (avail - cols * comp_w) / (cols - 1) if cols > 1 else 0
        for i, comp in enumerate(comps):
            ck, cn, cs = comp[0], comp[1], comp[2]
            sub = comp[3] if len(comp) > 3 else ""
            shp = comp[4] if len(comp) > 4 else "rect"
            r, c = divmod(i, cols)
            row_items = min(cols, n - r * cols)
            row_w = row_items * comp_w + (row_items - 1) * gap_x
            startx = (w - row_w) / 2
            cx = int(startx + c * (comp_w + gap_x))
            cy = pad_top + r * (comp_h + gap_y)
            self.add_comp(ck, key, cn, cs, cx, cy, comp_w, comp_h, sub, shp)
        return x, y, w, lane_h

    # -- edges -------------------------------------------------------------
    def add_edge(self, src: str, tgt: str, label: str = "", dashed: bool = False) -> None:
        self.cells.append(
            {
                "id": _next_id(),
                "value": label,
                "style": _edge_style(dashed=dashed),
                "edge": "1",
                "parent": "1",
                "source": self._id_map[src],
                "target": self._id_map[tgt],
            }
        )

    # -- legend ------------------------------------------------------------
    def add_legend(self, x: int, y: int, status_items: list[tuple[str, str]]) -> None:
        rows = "".join(
            f'<tr><td style="color:{c};padding:2px 8px 2px 0;font-size:12px">&#9679;</td>'
            f'<td style="padding:2px 0;font-size:10px;color:{INK}">{html.escape(t)}</td></tr>'
            for c, t in status_items
        )
        conn = (
            f'<tr><td style="color:{MUTED};padding:2px 8px 2px 0;font-size:11px">&#8594;</td>'
            f'<td style="padding:2px 0;font-size:10px;color:{INK}">Flux principal (données / prédiction)</td></tr>'
            f'<tr><td style="color:{MUTED};padding:2px 8px 2px 0;font-size:11px">&#8674;</td>'
            f'<td style="padding:2px 0;font-size:10px;color:{INK}">Lien optionnel / hot-reload / miroir</td></tr>'
        )
        value = (
            f"<div style='font-weight:bold;font-size:11px;color:{UM6P_BLUE};margin-bottom:4px'>"
            f"Légende — statut</div>"
            f"<table border='0' cellpadding='0' cellspacing='0'>{rows}</table>"
            f"<div style='font-weight:bold;font-size:11px;color:{UM6P_BLUE};margin:6px 0 4px'>"
            f"Connexions</div>"
            f"<table border='0' cellpadding='0' cellspacing='0'>{conn}</table>"
        )
        height = 44 + len(status_items) * 18 + 2 * 18 + 24
        self.cells.append(
            {
                "id": _next_id(),
                "value": value,
                "style": (
                    f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#FFFFFF;"
                    f"strokeColor=#CBD5E1;align=left;verticalAlign=top;fontSize=10;"
                    f"fontFamily={FONT};spacingLeft=10;spacingTop=8;shadow=1;"
                ),
                "vertex": "1",
                "parent": "1",
                "geo": {"x": x, "y": y, "width": 300, "height": height},
            }
        )

    # -- serialize ---------------------------------------------------------
    def to_xml(self) -> str:
        mxfile = ET.Element(
            "mxfile",
            {
                "host": "app.diagrams.net",
                "agent": "CAMPUS-Omega-generator",
                "version": "22.1.0",
                "type": "device",
            },
        )
        diagram = ET.SubElement(mxfile, "diagram", {"name": self.title, "id": "campus-omega"})
        model = ET.SubElement(
            diagram,
            "mxGraphModel",
            {
                "dx": "1400",
                "dy": "900",
                "grid": "1",
                "gridSize": "10",
                "guides": "1",
                "tooltips": "1",
                "connect": "1",
                "arrows": "1",
                "fold": "1",
                "page": "1",
                "pageScale": "1",
                "pageWidth": str(self.page_w),
                "pageHeight": str(self.page_h),
                "math": "0",
                "shadow": "0",
                "background": "#FFFFFF",
            },
        )
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", {"id": "0"})
        ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

        for cell in self.cells:
            attrs: dict[str, str] = {"id": cell["id"], "parent": cell.get("parent", "1")}
            if cell.get("value"):
                attrs["value"] = cell["value"]
            if cell.get("style"):
                attrs["style"] = cell["style"]
            if cell.get("vertex"):
                attrs["vertex"] = cell["vertex"]
            if cell.get("edge"):
                attrs["edge"] = cell["edge"]
            if cell.get("source"):
                attrs["source"] = cell["source"]
            if cell.get("target"):
                attrs["target"] = cell["target"]
            mx = ET.SubElement(root, "mxCell", attrs)
            if cell.get("edge"):
                ET.SubElement(mx, "mxGeometry", {"relative": "1", "as": "geometry"})
            elif "geo" in cell:
                g = cell["geo"]
                ET.SubElement(
                    mx,
                    "mxGeometry",
                    {
                        "x": str(g["x"]),
                        "y": str(g["y"]),
                        "width": str(g["width"]),
                        "height": str(g["height"]),
                        "as": "geometry",
                    },
                )

        ET.indent(mxfile, space="  ")
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(mxfile, encoding="unicode")


LEGEND_FULL = [
    ("#006E46", "Opérationnel — démo jury"),
    ("#E8A400", "Optionnel — clé GCP / NVIDIA"),
    ("#94A3B8", "Scaffold — module présent"),
    ("#64748B", "Roadmap — bord tireté, hors jury"),
    ("#C0392B", "Non impl. — hors scope"),
]


# ==========================================================================
# 1. Architecture globale
# ==========================================================================
def build_architecture_global() -> DiagramBuilder:
    d = DiagramBuilder("Architecture globale exécutive · UM6P Benguerir", 2160, 720)
    d.add_title_block("CAMPUS Ω — Architecture globale")

    ly = 110
    gap = 34
    x = 40
    _, _, w1, h1 = d.add_col_lane(
        "ingest", "1 · Ingestion télémétrie", "blue", x, ly,
        [
            ("sensors", "Compteurs IoT jumeau", "op", "Replay"),
            ("emqx", "EMQX · MQTT", "op"),
            ("entsoe", "ENTSO-E · A65", "opt"),
            ("kafka", "Kafka", "op", "", "cloud"),
            ("spark", "PySpark streaming", "roadmap"),
        ],
        cols=2,
    )
    x += w1 + gap
    _, _, w2, _ = d.add_col_lane(
        "lake", "2 · Medallion lakehouse", "green", x, ly,
        [
            ("delta", "Delta Lake", "scaffold"),
            ("minio", "MinIO · S3", "op", "", "cylinder"),
            ("gold", "Gold Parquet", "op"),
            ("feast", "Feast", "scaffold"),
            ("redis", "Redis online", "opt"),
            ("postgres", "PostgreSQL MLflow", "op", "", "database"),
        ],
        cols=2,
    )
    x += w2 + gap
    _, _, w3, _ = d.add_col_lane(
        "mlops", "3 · MLOps & suivi", "blue", x, ly,
        [
            ("train", "Entraînement", "op", "WAPE 2,07%"),
            ("lgbm", "LightGBM prévision", "op"),
            ("iforest", "Isolation Forest", "op"),
            ("mlflow", "MLflow Production", "op"),
            ("psi", "PSI drift", "op"),
            ("gitlab", "GitLab CI/CD", "op"),
        ],
        cols=2,
    )
    x += w3 + gap
    _, _, w4, h4 = d.add_col_lane(
        "brain", "4 · Agentic Brain · PFEBRAIN", "green", x, ly,
        [
            ("langgraph", "LangGraph 6 agents", "op"),
            ("embed", "MiniLM local", "op"),
            ("flashrank", "FlashRank", "op"),
            ("nemotron", "Nemotron embed", "opt"),
            ("qdrant", "Qdrant", "scaffold"),
            ("notion", "Notion RAG", "non_impl"),
            ("safety", "Safety NIM", "opt"),
            ("brainapi", "Brain API :8091", "op"),
        ],
        cols=2,
    )
    x += w4 + gap
    _, _, w5, h5 = d.add_col_lane(
        "serve", "5 · Serving & frontends", "blue", x, ly,
        [
            ("fastapi", "FastAPI local", "op"),
            ("graphql", "GraphQL", "roadmap"),
            ("cmd", "Command Center", "op", ":5173"),
            ("pbi", "Power BI Desktop", "op"),
            ("prom", "Prometheus", "op"),
            ("graf", "Grafana", "op"),
        ],
        cols=2,
    )

    lane_bottom = ly + max(h1, h4, h5)
    gy = lane_bottom + 46
    d.add_col_lane(
        "gcp", "6 · GCP · europe-west1 (optionnel)", "green", 380, gy,
        [
            ("gcsraw", "GCS Raw", "opt", "", "cloud"),
            ("gcsdelta", "GCS Delta", "opt", "", "cloud"),
            ("pubsub", "Pub/Sub ingest", "opt"),
            ("cbuild", "Cloud Build", "opt"),
            ("artreg", "Artifact Registry", "opt"),
            ("cloudrun", "Cloud Run API", "opt", "", "cloud"),
        ],
        cols=3,
    )

    d.add_edge("sensors", "emqx")
    d.add_edge("emqx", "kafka", "MQTT")
    d.add_edge("kafka", "gold", "stream")
    d.add_edge("gold", "minio")
    d.add_edge("gold", "lgbm", "features")
    d.add_edge("mlflow", "fastapi", "prod")
    d.add_edge("fastapi", "graf")
    d.add_edge("fastapi", "pbi")
    d.add_edge("fastapi", "brainapi", dashed=True)
    d.add_edge("brainapi", "cmd", dashed=True)
    d.add_edge("gitlab", "cloudrun", dashed=True)
    d.add_edge("delta", "gold", dashed=True)

    d.add_legend(40, gy, LEGEND_FULL)
    return d


# ==========================================================================
# 2. Phase 1 · local
# ==========================================================================
def build_phase1_local() -> DiagramBuilder:
    d = DiagramBuilder("Phase 1 · Prototype local (jury offline)", 1780, 760)
    d.add_title_block("CAMPUS Ω — Phase 1 · Prototype local")

    ly = 110
    gap = 32
    x = 40
    _, _, w1, h1 = d.add_col_lane(
        "src", "1 · Sources · Jumeau numérique", "blue", x, ly,
        [
            ("ashrae", "ASHRAE GEPIII", "op"),
            ("meteo", "Open-Meteo", "op"),
            ("mqtt", "MQTT replay 22 salles", "op"),
            ("twin", "digital_twin.json", "op"),
            ("timeline", "timeline 17 544 h", "op"),
            ("weather", "weather_benguerir.csv", "op"),
        ],
        cols=2,
    )
    x += w1 + gap
    _, _, w2, _ = d.add_col_lane(
        "ing", "2 · Ingestion IoT / streaming", "green", x, ly,
        [
            ("emqx", "EMQX :1883", "op"),
            ("kafka", "Kafka :9092", "op", "", "cloud"),
            ("kui", "Kafka UI :8080", "op"),
            ("tel", "telemetry_loop", "op", "replay"),
        ],
        cols=2,
    )
    x += w2 + gap
    _, _, w3, _ = d.add_col_lane(
        "etl", "3 · ETL local · Medallion", "blue", x, ly,
        [
            ("wf", "workflow.py CLI", "op"),
            ("spark", "PySpark jobs", "roadmap"),
            ("bg", "build_um6p_gold.py", "op"),
            ("minio", "MinIO :9000", "op", "", "cylinder"),
        ],
        cols=2,
    )
    x += w3 + gap
    d.add_col_lane(
        "gold", "4 · Gold · um6p-features-v1", "green", x, ly,
        [
            ("gp", "um6p_gold_features", "op", ".parquet"),
            ("gm", "manifest 13 993", "op"),
            ("ct", "23 features", "op"),
        ],
        cols=1,
    )

    by = ly + h1 + 42
    _, _, wb1, hb1 = d.add_col_lane(
        "ml", "5 · MLOps & serving", "blue", 40, by,
        [
            ("train", "train_um6p_forecast", "op"),
            ("mlflow", "MLflow :5000", "op"),
            ("api", "smart-eng-api :8000", "op"),
            ("drift", "GET /drift PSI", "op"),
        ],
        cols=2,
    )
    d.add_col_lane(
        "viz", "6 · Visualisation & décideur", "green", 40 + wb1 + gap, by,
        [
            ("graf", "Grafana :3000", "op"),
            ("prom", "Prometheus :9090", "op"),
            ("pbi", "campus_energy_CLEAN", "op", ".pbix"),
            ("cmd", "Command Center", "op", ":5173"),
            ("brain", "PFE Brain", "op", ":8091"),
        ],
        cols=3,
    )

    d.add_edge("ashrae", "twin")
    d.add_edge("twin", "mqtt")
    d.add_edge("mqtt", "emqx", "MQTT")
    d.add_edge("emqx", "kafka")
    d.add_edge("tel", "kafka")
    d.add_edge("kafka", "bg", "stream")
    d.add_edge("wf", "bg")
    d.add_edge("bg", "gp", "Gold")
    d.add_edge("gp", "minio")
    d.add_edge("gp", "train", "features")
    d.add_edge("train", "mlflow")
    d.add_edge("mlflow", "api", "prod")
    d.add_edge("api", "prom")
    d.add_edge("api", "pbi")
    d.add_edge("brain", "cmd", dashed=True)

    legend_y = by + hb1 + 30
    d.add_legend(40, legend_y, LEGEND_FULL[:4])
    d.page_h = legend_y + 190
    return d


# ==========================================================================
# 3. Phase 2 · GCP
# ==========================================================================
def build_phase2_gcp() -> DiagramBuilder:
    d = DiagramBuilder("Phase 2 · Cloud native GCP (europe-west1)", 1820, 720)
    d.add_title_block("CAMPUS Ω — Phase 2 · Cloud GCP")

    ly = 110
    gap = 32
    x = 40
    _, _, w1, h1 = d.add_col_lane(
        "src", "1 · Sources · Upload Bronze", "blue", x, ly,
        [
            ("ldata", "data/ CSV jumeau", "op"),
            ("upload", "upload_to_gcs.py", "opt"),
            ("gcsraw", "GCS RAW", "opt", "", "cloud"),
            ("ashpref", "gs://…/ashrae/", "opt"),
        ],
        cols=2,
    )
    x += w1 + gap
    _, _, w2, _ = d.add_col_lane(
        "stream", "2 · Streaming · Pub/Sub", "green", x, ly,
        [
            ("pscons", "raw_consumption", "opt"),
            ("pswea", "raw_weather", "opt"),
            ("prod", "pubsub_producer", "opt"),
        ],
        cols=2,
    )
    x += w2 + gap
    _, _, w3, _ = d.add_col_lane(
        "etl", "3 · ETL cloud · Medallion GCS", "blue", x, ly,
        [
            ("batch", "batch_medallion_gcs", "opt"),
            ("wfc", "workflow_cloud.py", "opt"),
            ("gcsd", "GCS DELTA", "opt", "", "cloud"),
            ("goldp", "gold/hourly_features", "opt"),
        ],
        cols=2,
    )
    x += w3 + gap
    d.add_col_lane(
        "cicd", "4 · CI/CD · GitLab → GCP", "green", x, ly,
        [
            ("glci", ".gitlab-ci.yml", "op"),
            ("cb", "Cloud Build", "opt"),
            ("ar", "Artifact Registry", "opt"),
            ("tf", "terraform/main.tf", "opt"),
        ],
        cols=2,
    )

    by = ly + h1 + 42
    _, _, wb1, hb1 = d.add_col_lane(
        "serve", "5 · Serving · europe-west1", "blue", 40, by,
        [
            ("cr", "smart-eng-api HTTPS", "opt", "", "cloud"),
            ("ep", "/predict /anomaly", "opt"),
            ("env", "MODEL_KIND=um6p", "opt"),
        ],
        cols=2,
    )
    d.add_col_lane(
        "cons", "6 · Consommation cloud", "green", 40 + wb1 + gap, by,
        [
            ("log", "Cloud Logging", "opt"),
            ("pbi", "Power BI export CSV", "op"),
            ("local", "Stack locale jury", "op"),
            ("mirror", "Même Dockerfile", "op"),
        ],
        cols=2,
    )

    d.add_edge("ldata", "upload")
    d.add_edge("upload", "gcsraw", "upload")
    d.add_edge("gcsraw", "batch")
    d.add_edge("batch", "goldp", "Gold")
    d.add_edge("wfc", "upload")
    d.add_edge("wfc", "batch")
    d.add_edge("glci", "cb", "CI")
    d.add_edge("cb", "ar")
    d.add_edge("ar", "cr", "deploy")
    d.add_edge("goldp", "cr", dashed=True)
    d.add_edge("local", "cr", dashed=True)

    legend_y = by + hb1 + 30
    d.add_legend(40, legend_y, LEGEND_FULL[:2] + [("#64748B", "Roadmap — Dataproc Serverless")])
    d.page_h = legend_y + 170
    return d


# ==========================================================================
# 4. ETL local · Medallion (vertical stack)
# ==========================================================================
def build_etl_local() -> DiagramBuilder:
    d = DiagramBuilder("Pipeline ETL local · Medallion Bronze / Silver / Gold", 980, 1260)
    d.add_title_block("CAMPUS Ω — ETL local · Medallion")

    W = 900
    x = 40
    y = 100
    gap = 28

    _, _, _, h = d.add_row_lane(
        "src", "Sources · data/", "blue", x, y, W,
        [
            ("tl", "timeline 17 544 h", "op"),
            ("we", "weather_benguerir.csv", "op"),
            ("tw", "um6p_digital_twin.json", "op"),
            ("af", "leak.feather ASHRAE", "op"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "bronze", "Bronze · Landing append-only", "blue", x, y, W,
        [
            ("bjob", "bronze_ingest.py", "roadmap"),
            ("bmin", "MinIO CSV/JSON", "op", "", "cylinder"),
            ("mqtt", "Payloads MQTT/Kafka", "op"),
            ("bnote", "Traçabilité ASHRAE", "op", "+ Open-Meteo"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "silver", "Silver · Nettoyage · Data Quality", "green", x, y, W,
        [
            ("sjob", "silver_transform.py", "roadmap"),
            ("dq", "dq_checks.py", "op"),
            ("prep", "um6p_preprocessing", "op"),
            ("out", "operational_start", "op", "2024-05-15"),
            ("sdel", "Delta intermédiaire", "scaffold"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "gold", "Gold · Features ML · KPIs", "green", x, y, W,
        [
            ("bg", "build_um6p_gold.py", "op"),
            ("gspark", "gold_aggregate.py", "roadmap"),
            ("gp", "um6p_gold_features", "op", ".parquet"),
            ("mf", "um6p_gold_manifest", "op", "v1"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "orch", "Orchestration · Publication", "blue", x, y, W,
        [
            ("wf", "workflow.py", "op"),
            ("med", "medallion_pipeline", "op"),
            ("mlf", "MLflow runs", "op"),
            ("pbiexp", "export_powerbi_data", "op"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "cons", "Consommateurs aval", "green", x, y, W,
        [
            ("tr", "train_um6p_forecast", "op"),
            ("api", "FastAPI serving", "op"),
            ("pbic", "Power BI sample CSV", "op"),
        ],
        cols=3, comp_w=195,
    )
    bottom = y + h

    d.add_edge("tl", "bmin")
    d.add_edge("we", "bmin")
    d.add_edge("tw", "bmin")
    d.add_edge("af", "bmin", "landing")
    d.add_edge("bmin", "dq", "Bronze→Silver")
    d.add_edge("dq", "prep")
    d.add_edge("prep", "out")
    d.add_edge("out", "bg", "Silver→Gold")
    d.add_edge("bg", "gp")
    d.add_edge("wf", "bg")
    d.add_edge("gp", "tr", "features")
    d.add_edge("gp", "pbic")
    d.add_edge("tr", "api")
    d.add_edge("sdel", "gspark", dashed=True)

    d.add_legend(40, bottom + 26, LEGEND_FULL[:4])
    d.page_h = bottom + 26 + 190
    return d


# ==========================================================================
# 5. ETL GCP · Medallion GCS (vertical stack)
# ==========================================================================
def build_etl_gcp() -> DiagramBuilder:
    d = DiagramBuilder("Pipeline ETL cloud GCP · Medallion GCS", 980, 1200)
    d.add_title_block("CAMPUS Ω — ETL cloud GCP")

    W = 900
    x = 40
    y = 100
    gap = 28

    _, _, _, h = d.add_row_lane(
        "auth", "Auth & Config GCP", "blue", x, y, W,
        [
            ("gauth", "gcloud auth login", "opt"),
            ("env", "gcp.env.example", "op"),
            ("sa", "GOOGLE_APPLICATION_", "opt", "CREDENTIALS"),
            ("reg", "europe-west1", "opt"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "bronze", "Bronze · GCS RAW", "blue", x, y, W,
        [
            ("up", "upload_to_gcs.py", "opt"),
            ("raw", "GCS_RAW_BUCKET", "opt", "", "cloud"),
            ("apath", "ashrae/ CSV landing", "opt"),
            ("psarc", "Pub/Sub → archive", "opt"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "silver", "Silver · Typage · Data Quality", "green", x, y, W,
        [
            ("batch", "batch_medallion_gcs", "opt"),
            ("delta", "GCS_DELTA_BUCKET", "opt", "", "cloud"),
            ("sparq", "silver/ Parquet", "opt"),
            ("datap", "Dataproc Serverless", "roadmap"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "gold", "Gold · Features analytiques", "green", x, y, W,
        [
            ("gp", "gold/hourly_features", "opt"),
            ("ct", "um6p-features-v1", "op", "aligné"),
            ("tr", "MLflow local train", "op"),
        ],
        cols=3, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "orch", "Orchestration · workflow_cloud.py", "blue", x, y, W,
        [
            ("su", "--step upload", "opt"),
            ("sm", "--step medallion", "opt"),
            ("sd", "--step deploy-api", "opt"),
            ("sall", "--step all", "opt"),
        ],
        cols=4, comp_w=195,
    )
    y += h + gap
    _, _, _, h = d.add_row_lane(
        "mir", "Miroir & Consommateurs", "green", x, y, W,
        [
            ("minio", "MinIO local", "op", "", "cylinder"),
            ("wfl", "workflow.py local", "op"),
            ("cr", "Cloud Run smart-eng", "opt", "", "cloud"),
            ("pbi", "Power BI exports", "op"),
        ],
        cols=4, comp_w=195,
    )
    bottom = y + h

    d.add_edge("up", "raw", "upload")
    d.add_edge("raw", "batch", "Bronze→Silver")
    d.add_edge("batch", "sparq")
    d.add_edge("batch", "gp", "Gold")
    d.add_edge("su", "up")
    d.add_edge("sm", "batch")
    d.add_edge("sd", "cr", "deploy")
    d.add_edge("minio", "raw", dashed=True)
    d.add_edge("wfl", "su", dashed=True)
    d.add_edge("datap", "batch", dashed=True)

    d.add_legend(40, bottom + 26, LEGEND_FULL[:4])
    d.page_h = bottom + 26 + 190
    return d


# ==========================================================================
# 6. Organisation des sources data/
# ==========================================================================
def build_data_sources() -> DiagramBuilder:
    d = DiagramBuilder("Organisation des sources de données · monorepo data/", 1080, 1120)
    d.add_title_block("CAMPUS Ω — Sources de données")

    x = 40
    gap = 34
    _, _, _, hroot = d.add_row_lane(
        "root", "PFE_IDEA/ · Monorepo CAMPUS Ω", "blue", x, 100, 976,
        [("data", "data/ · source partagée", "op")],
        cols=1, comp_w=260,
    )

    ly = 100 + hroot + gap
    _, _, wc1, hc1 = d.add_col_lane(
        "twin", "Jumeau numérique UM6P · Benguerir", "blue", 40, ly,
        [
            ("tj", "um6p_digital_twin.json", "op"),
            ("tl", "timeline 17 544 h", "op"),
            ("we", "weather_benguerir", "op"),
            ("doc", "DATA_LOGIC.md", "op"),
        ],
        cols=2, comp_w=200,
    )
    d.add_col_lane(
        "ash", "Sources ASHRAE · profils de charge", "blue", 40 + wc1 + gap, ly,
        [
            ("lf", "leak.feather 431 bât.", "op"),
            ("az", "ashrae-energy-pred.zip", "op"),
            ("tc", "train.csv", "op"),
            ("s15", "site15-cornell/", "op"),
            ("s4", "ucb-leakage-site-4/", "op"),
            ("kg", "kaggle_kernel_output/", "op"),
        ],
        cols=2, comp_w=200,
    )

    my = ly + max(hc1, 0) + gap
    _, _, wc2, hc2 = d.add_col_lane(
        "aux", "Datasets auxiliaires · EDA", "green", 40, my,
        [
            ("asu", "asu-buildings-energy/", "op"),
            ("pk", "site0.pkl · site1.pkl", "op"),
            ("meta", "building_metadata.csv", "op"),
        ],
        cols=2, comp_w=200,
    )
    _, _, wexp, hexp = d.add_col_lane(
        "exp", "powerbi_exports/ · snapshots API", "green", 40 + wc2 + gap, my,
        [
            ("gs", "um6p_gold_sample.csv", "op"),
            ("gm", "gold_sample_manifest", "op"),
            ("ml", "mlflow_runs.csv", "op"),
            ("dr", "drift_features.csv", "op"),
            ("pr", "api_prometheus_metrics", "op"),
            ("em", "export_manifest.json", "op"),
        ],
        cols=2, comp_w=200,
    )

    ty = my + max(hc2, 0) + gap
    _, _, wc3, hc3 = d.add_col_lane(
        "tgt", "Cible Gold · pipeline_2_ai/artifacts/", "green", 40, ty,
        [
            ("gp", "um6p_gold_features", "op", ".parquet"),
            ("mf", "manifest 13 993 lignes", "op"),
            ("ct", "um6p-features-v1", "op", "23 features"),
        ],
        cols=2, comp_w=200,
    )
    d.add_col_lane(
        "scr", "Scripts · apps/iot-edge & scripts/", "blue", 40 + wc3 + gap, ty,
        [
            ("et", "export_um6p_dataset.py", "op"),
            ("bg", "build_um6p_gold.py", "op"),
            ("ep", "export_powerbi_data.py", "op"),
        ],
        cols=2, comp_w=200,
    )
    bottom = ty + hc3

    d.add_edge("data", "tj")
    d.add_edge("lf", "et")
    d.add_edge("we", "et")
    d.add_edge("et", "tj", "build twin")
    d.add_edge("tl", "bg")
    d.add_edge("bg", "gp", "Gold")
    d.add_edge("gp", "gs", dashed=True)
    d.add_edge("ep", "gs")

    _ = hexp
    d.add_legend(40, bottom + 26, [("#006E46", "Opérationnel — fichiers repo présents")])
    d.page_h = bottom + 26 + 130
    return d


OUTPUTS = {
    "campus_omega_architecture_global.drawio": build_architecture_global,
    "campus_omega_phase1_local.drawio": build_phase1_local,
    "campus_omega_phase2_gcp.drawio": build_phase2_gcp,
    "campus_omega_etl_local_medallion.drawio": build_etl_local,
    "campus_omega_etl_gcp_medallion.drawio": build_etl_gcp,
    "campus_omega_data_sources_org.drawio": build_data_sources,
}


def main() -> None:
    out_dir = Path(__file__).parent
    for filename, builder_fn in OUTPUTS.items():
        path = out_dir / filename
        path.write_text(builder_fn().to_xml(), encoding="utf-8")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()

"""Professional Mermaid diagrams — enterprise theme, no decorative icons."""

from __future__ import annotations

import re

from pfe_brain.graph.schema import GraphEdgeView, GraphNodeView

TYPE_STYLE: dict[str, tuple[str, str]] = {
    "Project": ("project", "#0176D3"),
    "Person": ("person", "#9050E9"),
    "Stack": ("stack", "#1B96FF"),
    "Pipeline": ("pipeline", "#06A59A"),
    "Dataset": ("dataset", "#E07300"),
    "MLModel": ("model", "#BA0517"),
    "Technology": ("tech", "#5C5C5C"),
    "Deliverable": ("deliverable", "#2E844A"),
    "Metric": ("metric", "#056764"),
}

MERMAID_THEME = """%%{init: {
  'theme': 'base',
  'themeVariables': {
    'primaryColor': '#EEF4FF',
    'primaryTextColor': '#032D60',
    'primaryBorderColor': '#0176D3',
    'lineColor': '#0176D3',
    'secondaryColor': '#F4F6F9',
    'tertiaryColor': '#FFFFFF',
    'fontFamily': 'Segoe UI, system-ui, sans-serif',
    'fontSize': '13px'
  }
}}%%"""


def _safe_id(node_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]", "_", node_id)


def _short_label(name: str, max_len: int = 28) -> str:
    name = name.replace('"', "'")
    return name if len(name) <= max_len else name[: max_len - 1] + "..."


def render_subgraph(nodes: list[GraphNodeView], edges: list[GraphEdgeView], title: str = "") -> str:
    if not nodes:
        return f"{MERMAID_THEME}\nflowchart LR\n  empty[Aucun noeud]"

    by_type: dict[str, list[GraphNodeView]] = {}
    for n in nodes:
        by_type.setdefault(n.entity_type, []).append(n)

    lines = [MERMAID_THEME, "flowchart TB"]
    id_map: dict[str, str] = {}

    for etype, group in sorted(by_type.items()):
        sg_id = _safe_id(f"sg_{etype}")
        lines.append(f"  subgraph {sg_id}[{etype}]")
        for n in group[:12]:
            nid = _safe_id(n.id)
            id_map[n.id] = nid
            lines.append(f'    {nid}["{_short_label(n.name)}"]')
        lines.append("  end")

    seen: set[tuple[str, str]] = set()
    for e in edges[:40]:
        s, t = id_map.get(e.source), id_map.get(e.target)
        if not s or not t or (s, t) in seen:
            continue
        seen.add((s, t))
        pred = e.predicate.replace("_", " ")
        lines.append(f"  {s} -->|{pred}| {t}")

    lines.append("")
    for etype, (_, color) in TYPE_STYLE.items():
        if etype in by_type:
            cls = etype.lower().replace("mlmodel", "model")
            lines.append(f"  classDef {cls} fill:{color}18,stroke:{color},color:#032D60,stroke-width:1.5px")
    for n in nodes[:30]:
        nid = id_map.get(n.id)
        if nid:
            cls = n.entity_type.lower().replace("mlmodel", "model")
            lines.append(f"  class {nid} {cls}")

    return "\n".join(lines)


ARCHITECTURE_DIAGRAM = f"""
{MERMAID_THEME}
flowchart TB
  subgraph SOURCES[Sources de donnees]
    ASHRAE[ASHRAE leak.feather]
    METEO[Open-Meteo Benguerir]
    MQTT[Simulateur MQTT]
  end

  subgraph CLOUD[Smart-Eng Cloud Batch]
    direction TB
    ING1[Ingestion CSV GCS]
    BRONZE[Bronze Layer]
    SILVER[Silver Layer]
    GOLD[Gold Layer 24 features]
    ML[Evaluation 10 modeles]
    XGB[XGBoost Production]
    MLF[MLflow Registry]
    API[FastAPI predict]
    OBS1[Grafana Prometheus]
  end

  subgraph IOT[smart-campus-iot Edge Stream]
    direction TB
    EMQX[EMQX MQTT]
    KAFKA[Apache Kafka]
    SPARK[PySpark Streaming]
    DELTA[Delta Lake]
    ONNX[ONNX Anomalies]
    HX[HorizonX Dashboard]
  end

  subgraph TWIN[Jumeau numerique UM6P]
    ROOMS[22 salles 3 batiments]
    TIMELINE[Timeline 2024-2025]
  end

  subgraph DELIV[Livrables]
    RPT[Rapport PDF]
    FIGS[Graphiques ML]
  end

  ASHRAE --> ING1
  METEO --> ING1
  MQTT --> EMQX
  ASHRAE --> EMQX
  ING1 --> BRONZE --> SILVER --> GOLD --> ML --> XGB
  XGB --> MLF --> API --> OBS1
  EMQX --> KAFKA --> SPARK --> DELTA --> ONNX --> HX
  ASHRAE -.-> TWIN
  METEO -.-> TWIN
  ROOMS --> TIMELINE
  XGB --> DELIV
  HX --> DELIV
  OBS1 --> DELIV

  classDef prod fill:#0176D318,stroke:#0176D3,color:#032D60,stroke-width:2px
  classDef layer fill:#06A59A18,stroke:#06A59A,color:#032D60
  class XGB,MLF,API prod
  class BRONZE,SILVER,GOLD layer
""".strip()


ML_COMPARISON_DIAGRAM = f"""
{MERMAID_THEME}
flowchart LR
  subgraph BASE[Baselines]
    P[Persistence MAPE 7.5pct]
    MA[Moving Avg 24h]
    SN[Seasonal Naive]
  end

  subgraph LINEAR[Lineaires]
    R[Ridge]
    EN[ElasticNet]
  end

  subgraph ENSEMBLE[Ensembles]
    RF[Random Forest MAPE 7.8pct]
    ET[Extra Trees]
  end

  subgraph BOOST[Boosting]
    XGB[XGBoost PROD WAPE 8pct]
    LGBM[LightGBM MAPE 10.3pct]
    GB[Gradient Boosting]
  end

  GOLD[(Gold Dataset 424k)] --> BASE
  GOLD --> LINEAR
  GOLD --> ENSEMBLE
  GOLD --> BOOST
  P -->|baseline| XGB
  RF -->|RMSE CV| XGB
  XGB --> MLF[MLflow Production]
  MLF --> API[FastAPI 3ms]

  classDef prod fill:#0176D318,stroke:#0176D3,stroke-width:2px
  class XGB,MLF,API prod
""".strip()


AGENT_PIPELINE_DIAGRAM = f"""
{MERMAID_THEME}
flowchart LR
  U([Utilisateur]) -->|requete| O[Orchestrator]
  O --> M[Memory Manager]
  M --> G[Graph Navigator]
  G --> P[Planner LLM]
  P --> C[Critic]
  C -->|revise| P
  C -->|accept| R([Reponse documentee])

  subgraph MEM[Couche connaissance]
    DOCS[(Index documentaire)]
    GRAPH[(Graphe projet)]
  end
  M --> DOCS
  G --> GRAPH

  classDef agent fill:#EEF4FF,stroke:#0176D3,color:#032D60
  class O,M,G,P,C agent
""".strip()


ENTITY_MAP_DIAGRAM = f"""
{MERMAID_THEME}
mindmap
  root((Smart Campus Energy))
    Stacks
      Smart-Eng
        Data Pipeline
        AI Pipeline
        Analytics
      smart-campus-iot
        MQTT Kafka
        Spark Delta
        HorizonX
    Donnees
      Jumeau UM6P
      ASHRAE
      Open-Meteo
    Modeles ML
      XGBoost prod
      Persistence
      Random Forest
      LightGBM
    MLOps
      MLflow
      FastAPI
      Grafana
    Livrables
      Rapport
      Graphiques
""".strip()


ENERGY_FLOW_DIAGRAM = f"""
{MERMAID_THEME}
flowchart TB
  WX[Meteo] --> TOT[Consommation kWh]
  PROF[Profils UM6P] --> TOT
  TOT --> PEAK[Pic kW]
  TOT --> LOSS[Pertes kWh]
  LOSS --> DEVI[Devi / analyse]
  TOT --> REC[Recommandations MAD]
""".strip()


DIAGRAM_CATALOG: dict[str, tuple[str, str]] = {
    "architecture": ("Architecture systeme", ARCHITECTURE_DIAGRAM),
    "ml": ("Comparaison modeles ML", ML_COMPARISON_DIAGRAM),
    "agents": ("Orchestration multi-agent", AGENT_PIPELINE_DIAGRAM),
    "mindmap": ("Vue d'ensemble projet", ENTITY_MAP_DIAGRAM),
    "energy-flow": ("Flux energie campus", ENERGY_FLOW_DIAGRAM),
}


def get_diagram(diagram_id: str) -> tuple[str, str]:
    return DIAGRAM_CATALOG.get(diagram_id, ("", ""))

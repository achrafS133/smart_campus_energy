import type { HorizonxSnapshot } from "../types/horizonx";
import type { DriftSummary } from "../hooks/useDrift";
import type { HealthStatus } from "../services/healthCheck";

export type GraphLayer =
  | "root"
  | "stack"
  | "pipeline"
  | "medallion"
  | "model"
  | "serving"
  | "edge"
  | "building"
  | "sensor";

/** Visual state driven by live data — controls node color / pulse in the graph. */
export type NodeStatus = "idle" | "active" | "warning" | "anomaly" | "offline";

export interface CampusNode {
  id: string;
  label: string;
  layer: GraphLayer;
  x: number;
  y: number;
  accent?: "cyan" | "gold" | "violet" | "emerald";
  status?: NodeStatus;
  metric?: string;
}

export interface CampusEdge {
  from: string;
  to: string;
  live?: boolean;
}

/** Business-friendly pipeline layout — no repo/folder names. */
export const CAMPUS_NODES: CampusNode[] = [
  { id: "pfe", label: "UM6P Campus Energy", layer: "root", x: 50, y: 6, accent: "gold" },

  { id: "smart-eng", label: "ML Platform", layer: "stack", x: 28, y: 18, accent: "cyan" },
  { id: "iot", label: "IoT Edge", layer: "stack", x: 72, y: 18, accent: "cyan" },

  { id: "pipe-data", label: "Data Ingestion", layer: "pipeline", x: 15, y: 32 },
  { id: "pipe-ai", label: "Feature Engineering", layer: "pipeline", x: 38, y: 32 },
  { id: "pipe-analytics", label: "Analytics", layer: "pipeline", x: 62, y: 32 },
  { id: "pipe-edge", label: "Stream Processing", layer: "pipeline", x: 85, y: 32 },

  { id: "bronze", label: "Raw Data", layer: "medallion", x: 20, y: 45 },
  { id: "silver", label: "Cleaned Data", layer: "medallion", x: 34, y: 45 },
  { id: "gold", label: "Features (23)", layer: "medallion", x: 48, y: 45, accent: "gold" },

  { id: "lgbm", label: "LightGBM · 2.07% WAPE", layer: "model", x: 30, y: 58, accent: "emerald" },
  { id: "if", label: "Isolation Forest", layer: "model", x: 46, y: 58 },
  { id: "xgb", label: "XGBoost (ref)", layer: "model", x: 62, y: 58 },

  { id: "fastapi", label: "Inference API", layer: "serving", x: 24, y: 72, accent: "cyan" },
  { id: "cloudrun", label: "Cloud Deploy", layer: "serving", x: 40, y: 72 },
  { id: "mlflow", label: "Model Registry", layer: "serving", x: 56, y: 72 },

  { id: "kafka", label: "Kafka", layer: "edge", x: 80, y: 58 },
  { id: "entsoe", label: "Grid Data", layer: "edge", x: 92, y: 58, accent: "gold" },
  { id: "emqx", label: "MQTT Broker", layer: "edge", x: 72, y: 72, accent: "violet" },
  { id: "horizonx", label: "Live Dashboard", layer: "edge", x: 88, y: 72, accent: "violet" },
];

export const CAMPUS_EDGES: CampusEdge[] = [
  { from: "pfe", to: "smart-eng" },
  { from: "pfe", to: "iot" },
  { from: "smart-eng", to: "pipe-data" },
  { from: "smart-eng", to: "pipe-ai" },
  { from: "smart-eng", to: "pipe-analytics" },
  { from: "iot", to: "pipe-edge" },
  { from: "pipe-data", to: "bronze" },
  { from: "bronze", to: "silver" },
  { from: "silver", to: "gold" },
  { from: "pipe-ai", to: "gold" },
  { from: "gold", to: "lgbm" },
  { from: "gold", to: "if" },
  { from: "gold", to: "xgb" },
  { from: "lgbm", to: "fastapi" },
  { from: "lgbm", to: "mlflow" },
  { from: "fastapi", to: "cloudrun" },
  { from: "pipe-edge", to: "emqx" },
  { from: "entsoe", to: "kafka", live: true },
  { from: "emqx", to: "kafka" },
  { from: "kafka", to: "horizonx" },
  { from: "pipe-analytics", to: "horizonx" },
];

export const LAYER_LABELS: Record<GraphLayer, string> = {
  root: "CAMPUS",
  stack: "PLATFORMS",
  pipeline: "PIPELINE",
  medallion: "DATA LAYERS",
  model: "ML MODELS",
  serving: "SERVING",
  edge: "IOT & STREAM",
  building: "BUILDINGS",
  sensor: "SENSORS",
};

export const STATUS_COLOR: Record<NodeStatus, string> = {
  idle: "#64748b",
  active: "#34d399",
  warning: "#f59e0b",
  anomaly: "#ef4444",
  offline: "#334155",
};

const BUILDING_WARN_KW = 90;
const BUILDING_ANOMALY_KW = 140;

export type MlopsNodeHints = Partial<Record<string, NodeStatus>>;

export function buildLiveGraph(
  snapshot: HorizonxSnapshot | null,
  health: Partial<Record<string, HealthStatus>> = {},
  drift: DriftSummary | null = null,
  anomalyBuildingId: string | null = null,
  mlopsNodes: MlopsNodeHints = {},
): { nodes: CampusNode[]; edges: CampusEdge[] } {
  const nodes: CampusNode[] = [];
  const edges: CampusEdge[] = [...CAMPUS_EDGES];

  const healthToStatus = (h?: HealthStatus): NodeStatus =>
    h === "up" ? "active" : h === "down" ? "offline" : "idle";

  const infraHealthKey: Record<string, string> = {
    fastapi: "api",
    mlflow: "mlflow",
    emqx: "emqx",
    horizonx: "horizonx",
  };

  const streaming = Boolean(snapshot?.mqtt_ready ?? snapshot);

  const liveEdgePairs = new Set<string>();
  if (streaming) {
    for (const pair of [
      "pipe-edge|emqx",
      "emqx|kafka",
      "kafka|horizonx",
      "entsoe|kafka",
      "lgbm|fastapi",
    ]) {
      liveEdgePairs.add(pair);
    }
  }

  for (const node of CAMPUS_NODES) {
    let status: NodeStatus = node.status ?? "idle";
    const hKey = infraHealthKey[node.id];
    if (hKey) status = healthToStatus(health[hKey]);
    if ((node.id === "kafka" || node.id === "horizonx" || node.id === "emqx" || node.id === "entsoe") && streaming) {
      status = "active";
    }
    if (node.id === "lgbm" && drift?.enabled) {
      status =
        drift.overall_status === "significant"
          ? "anomaly"
          : drift.overall_status === "moderate"
            ? "warning"
            : "active";
    }
    const mlopsHint = mlopsNodes[node.id];
    if (mlopsHint) status = mlopsHint;
    nodes.push({ ...node, status });
  }

  const buildings = snapshot?.buildings ?? [];
  const n = buildings.length;
  buildings.forEach((b, i) => {
    const x = n === 1 ? 50 : 18 + (i * (82 - 18)) / (n - 1);
    const id = `bld-${b.id}`;
    let status: NodeStatus =
      b.kw >= BUILDING_ANOMALY_KW ? "anomaly" : b.kw >= BUILDING_WARN_KW ? "warning" : "active";
    if (anomalyBuildingId && id === anomalyBuildingId) status = "anomaly";
    nodes.push({
      id,
      label: `${b.name} · ${Math.round(b.kw)} kW`,
      layer: "building",
      x,
      y: 94,
      accent: "violet",
      status,
      metric: `${b.kw.toFixed(1)} kW`,
    });
    edges.push({ from: "horizonx", to: id, live: streaming });
  });

  for (const e of edges) {
    if (liveEdgePairs.has(`${e.from}|${e.to}`)) e.live = true;
  }

  return { nodes, edges };
}

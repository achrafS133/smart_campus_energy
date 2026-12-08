import { useCallback, useEffect, useState } from "react";
import { checkHealth, type HealthStatus } from "../services/healthCheck";

export interface CommandCenterMetrics {
  api: HealthStatus;
  brain: HealthStatus;
  horizonx: HealthStatus;
  mlflow: HealthStatus;
  grafana: HealthStatus;
  emqx: HealthStatus;
  kafka: HealthStatus;
  campusLoadKw: number | null;
  activeRooms: number | null;
  mqttMessages: number | null;
  modelName: string | null;
  wape: string;
  lastUpdated: Date;
}

const INITIAL: CommandCenterMetrics = {
  api: "unknown",
  brain: "unknown",
  horizonx: "unknown",
  mlflow: "unknown",
  grafana: "unknown",
  emqx: "unknown",
  kafka: "unknown",
  campusLoadKw: null,
  activeRooms: null,
  mqttMessages: null,
  modelName: null,
  wape: "2,07 %",
  lastUpdated: new Date(),
};

async function fetchHorizonx(): Promise<{
  mqtt_ready?: boolean;
  total_messages?: number;
  active_rooms?: number;
  campus_load_kw?: number;
}> {
  try {
    const res = await fetch("/api/horizonx/health", { signal: AbortSignal.timeout(4000) });
    if (!res.ok) return {};
    const health = await res.json();
    const stateRes = await fetch("/api/horizonx/state", { signal: AbortSignal.timeout(4000) });
    const state = stateRes.ok ? await stateRes.json() : {};
    return {
      ...health,
      campus_load_kw: state.campus_load_kw ?? state.total_kw,
      active_rooms: state.active_rooms ?? health.active_rooms,
      total_messages: state.message_count ?? health.total_messages,
    };
  } catch {
    return {};
  }
}

async function fetchModelInfo(): Promise<string | null> {
  try {
    const res = await fetch("/api/ml/model-info", { signal: AbortSignal.timeout(4000) });
    if (!res.ok) return null;
    const data = await res.json();
    return data.name ?? null;
  } catch {
    return null;
  }
}

export function useCommandCenterData(pollMs = 8000) {
  const [metrics, setMetrics] = useState<CommandCenterMetrics>(INITIAL);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const [api, brain, mlflow, grafana, emqx, kafka, hx, modelName] = await Promise.all([
      checkHealth("/health/api").then((r) => r.status),
      checkHealth("/health/brain").then((r) => r.status),
      checkHealth("/health/mlflow").then((r) => r.status),
      checkHealth("/health/grafana").then((r) => r.status),
      checkHealth("/health/emqx").then((r) => r.status),
      checkHealth("/health/kafka-ui").then((r) => r.status),
      fetchHorizonx(),
      fetchModelInfo(),
    ]);

    setMetrics({
      api,
      brain,
      horizonx: hx.mqtt_ready ? "up" : "unknown",
      mlflow,
      grafana,
      emqx,
      kafka,
      campusLoadKw: hx.campus_load_kw ?? null,
      activeRooms: hx.active_rooms ?? null,
      mqttMessages: hx.total_messages ?? null,
      modelName,
      wape: "2,07 %",
      lastUpdated: new Date(),
    });
    setLoading(false);
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, pollMs);
    return () => clearInterval(id);
  }, [refresh, pollMs]);

  const flowStatus: "stable" | "degraded" | "offline" =
    metrics.api === "up" && metrics.kafka === "up" && (metrics.horizonx === "up" || metrics.emqx === "up")
      ? "stable"
      : metrics.api === "up"
        ? "degraded"
        : "offline";

  const onlineServices = [metrics.api, metrics.brain, metrics.mlflow, metrics.grafana, metrics.emqx, metrics.kafka].filter(
    (s) => s === "up",
  ).length;

  return { metrics, loading, refresh, flowStatus, onlineServices };
}

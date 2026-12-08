import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronDown, ChevronUp } from "lucide-react";
import { AuditReportButton } from "../components/omega/AuditReportButton";
import { CampusGraphView } from "../components/omega/CampusGraphView";
import { CostSavingsPanel } from "../components/omega/CostSavingsPanel";
import { DomainActivityStrip } from "../components/omega/DomainActivityStrip";
import { ExecutiveFlowStrip } from "../components/omega/ExecutiveFlowStrip";
import { ExecutiveKpiRow } from "../components/omega/ExecutiveKpiRow";
import { FlowStatusBar } from "../components/omega/FlowStatusBar";
import { MetricsSidebar } from "../components/omega/MetricsSidebar";
import { ModelProductionCards } from "../components/omega/ModelProductionCards";
import type { NodeStatus } from "../data/campusGraph";
import { useCommandCenterData } from "../hooks/useCommandCenterData";
import { useHorizonxSSE } from "../hooks/useHorizonxSSE";
import { useDrift } from "../hooks/useDrift";
import { useAnomaly } from "../hooks/useAnomaly";
import { ML_API_DOCS_URL, ML_API_IS_CLOUD, ML_API_LABEL } from "../config/mlApi";
import { useMlMetrics } from "../hooks/useMlMetrics";
import { useMlopsStatus } from "../hooks/useMlopsStatus";

const REPLAY_CMD = "powershell -File scripts\\start_demo.ps1 -Replay";

export function CommandCenterPage() {
  const mlMetrics = useMlMetrics();
  const { metrics, loading, refresh, flowStatus, onlineServices } = useCommandCenterData();
  const live = useHorizonxSSE();
  const { drift } = useDrift();
  const anomaly = useAnomaly(live.snapshot);
  const { status: mlops } = useMlopsStatus();
  const [showGraph, setShowGraph] = useState(false);

  const healthMap = useMemo(
    () => ({
      api: metrics.api,
      mlflow: metrics.mlflow,
      emqx: metrics.emqx,
      horizonx: live.connected ? ("up" as const) : metrics.horizonx,
    }),
    [metrics.api, metrics.mlflow, metrics.emqx, metrics.horizonx, live.connected],
  );

  const mergedMetrics = useMemo(
    () => ({
      ...metrics,
      horizonx: live.connected ? ("up" as const) : metrics.horizonx,
      campusLoadKw: live.snapshot?.campus_load_kw ?? metrics.campusLoadKw,
      activeRooms: live.snapshot?.active_rooms ?? metrics.activeRooms,
      mqttMessages: live.snapshot?.total_messages ?? metrics.mqttMessages,
    }),
    [metrics, live.connected, live.snapshot],
  );

  const mlopsNodes = useMemo(() => {
    const out: Partial<Record<string, NodeStatus>> = {};
    for (const [id, st] of Object.entries(mlops.nodes || {})) {
      if (st === "active" || st === "warning" || st === "anomaly" || st === "offline" || st === "idle") {
        if (mlops.state === "running" || mlops.state === "success" || mlops.state === "failed") {
          out[id] = st;
        }
      }
    }
    return out;
  }, [mlops.nodes, mlops.state]);

  return (
    <div className="fixed inset-0 z-[100] flex flex-col bg-[#060810] text-slate-200">
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          background:
            "radial-gradient(ellipse 80% 50% at 50% -10%, rgba(34,211,238,0.08), transparent), radial-gradient(ellipse 60% 40% at 100% 100%, rgba(201,162,39,0.05), transparent)",
        }}
      />

      <div className="relative z-10 flex min-h-0 flex-1 flex-col">
        <FlowStatusBar
          flowStatus={flowStatus}
          metrics={mergedMetrics}
          onlineServices={onlineServices}
          mlMetrics={mlMetrics}
        />

        <div className="flex items-center justify-between border-b border-white/5 px-4 py-1.5 font-mono text-[10px] text-slate-400">
          <span>
            {loading ? "Sync…" : "Live"}
            {ML_API_IS_CLOUD && <span className="ml-2 text-cyan-300">· {ML_API_LABEL}</span>}
            {" · "}
            <span className={live.transport === "sse" ? "text-emerald-400" : "text-amber-400"}>
              {live.transport.toUpperCase()}
            </span>
            {drift?.enabled && (
              <span className="ml-2">· drift {drift.overall_status.replace("_", " ")}</span>
            )}
            {mlops.state !== "idle" && (
              <span
                className={
                  mlops.state === "running"
                    ? "ml-2 text-red-400"
                    : mlops.state === "success"
                      ? "ml-2 text-emerald-400"
                      : "ml-2 text-amber-400"
                }
              >
                · retrain {mlops.state}
              </span>
            )}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              title={REPLAY_CMD}
              onClick={() => void navigator.clipboard.writeText(REPLAY_CMD)}
              className="rounded border border-white/10 px-2 py-0.5 text-amber-300 transition-colors hover:border-amber-400/30"
            >
              Replay demo ⧉
            </button>
            {ML_API_IS_CLOUD && (
              <a
                href={ML_API_DOCS_URL}
                target="_blank"
                rel="noreferrer"
                className="rounded border border-white/10 px-2 py-0.5 text-emerald-300 hover:border-emerald-400/30"
              >
                API docs ↗
              </a>
            )}
            <AuditReportButton />
            <button
              type="button"
              onClick={() => refresh()}
              className="rounded border border-white/10 px-2 py-0.5 hover:border-cyan-400/30"
            >
              Refresh
            </button>
            <Link to="/" className="rounded border border-white/10 px-2 py-0.5 hover:text-white">
              ← Portail
            </Link>
          </div>
        </div>

        <ExecutiveKpiRow
          metrics={mergedMetrics}
          campusLoadKw={mergedMetrics.campusLoadKw}
          activeRooms={mergedMetrics.activeRooms}
          mlMetrics={mlMetrics}
          drift={drift}
        />

        <div className="grid min-h-0 flex-1 grid-cols-1 gap-0 lg:grid-cols-[1fr_280px]">
          <main className="flex min-h-0 flex-col gap-3 overflow-y-auto p-4">
            <ExecutiveFlowStrip
              metrics={mergedMetrics}
              sseConnected={live.connected}
              mqttReady={live.snapshot?.mqtt_ready}
            />

            <MetricsSidebar
              metrics={mergedMetrics}
              snapshot={live.snapshot}
              drift={drift}
              anomaly={anomaly}
              mlMetrics={mlMetrics}
              compact
            />

            <div>
              <button
                type="button"
                onClick={() => setShowGraph((v) => !v)}
                className="flex w-full items-center justify-between rounded-lg border border-white/8 bg-slate-950/30 px-3 py-2 text-[10px] uppercase tracking-widest text-slate-500 transition-colors hover:border-cyan-400/25 hover:text-slate-300"
              >
                <span>Campus topology (optional)</span>
                {showGraph ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              </button>
              {showGraph && (
                <div className="mt-2 max-h-[360px] overflow-hidden rounded-lg border border-white/8">
                  <CampusGraphView
                    snapshot={live.snapshot}
                    health={healthMap}
                    drift={drift}
                    anomalyBuildingId={anomaly.topBuildingId}
                    mlopsNodes={mlopsNodes}
                    mlops={mlops}
                    embedded
                  />
                </div>
              )}
            </div>
          </main>

          <aside className="flex min-h-0 flex-col gap-4 overflow-y-auto border-l border-white/5 p-4">
            <ModelProductionCards metrics={mergedMetrics} />
            <CostSavingsPanel
              campusLoadKw={mergedMetrics.campusLoadKw}
              snapshot={live.snapshot}
            />
          </aside>
        </div>

        <DomainActivityStrip snapshot={live.snapshot} />
      </div>
    </div>
  );
}

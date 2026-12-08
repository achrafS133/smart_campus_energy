import { useMemo, useState } from "react";
import {
  buildLiveGraph,
  LAYER_LABELS,
  STATUS_COLOR,
  type CampusNode,
  type NodeStatus,
} from "../../data/campusGraph";
import type { HorizonxSnapshot } from "../../types/horizonx";
import type { DriftSummary } from "../../hooks/useDrift";
import type { HealthStatus } from "../../services/healthCheck";
import { CommandCenter3DGraph } from "../CommandCenter3DGraph";
import { CytoscapeGraph } from "./CytoscapeGraph";
import type { MlopsStatus } from "../../hooks/useMlopsStatus";

interface CampusGraphViewProps {
  snapshot: HorizonxSnapshot | null;
  health?: Partial<Record<string, HealthStatus>>;
  drift?: DriftSummary | null;
  anomalyBuildingId?: string | null;
  mlopsNodes?: Partial<Record<string, NodeStatus>>;
  mlops?: MlopsStatus | null;
  /** Collapsed mini view inside executive dashboard. */
  embedded?: boolean;
}

type GraphMode = "2d" | "3d";

const STATUS_LABEL: Record<NodeStatus, string> = {
  idle: "Idle",
  active: "Active",
  warning: "Warning",
  anomaly: "Anomaly",
  offline: "Offline",
};

export function CampusGraphView({
  snapshot,
  health = {},
  drift = null,
  anomalyBuildingId = null,
  mlopsNodes = {},
  mlops = null,
  embedded = false,
}: CampusGraphViewProps) {
  const [selected, setSelected] = useState<CampusNode | null>(null);
  const [mode, setMode] = useState<GraphMode>(embedded ? "2d" : "3d");

  const liveIntensity = useMemo(() => {
    if (!snapshot) return 0.2;
    const msg = Math.min(1, (snapshot.total_messages ?? 0) / 500);
    const rooms = Math.min(1, (snapshot.active_rooms ?? 0) / 24);
    return Math.max(0.25, (msg + rooms) / 2);
  }, [snapshot]);

  // ── Live graph model: static backbone + streamed campus buildings ──────────
  const { nodes, edges } = useMemo(
    () => buildLiveGraph(snapshot, health, drift, anomalyBuildingId, mlopsNodes),
    [snapshot, health, drift, anomalyBuildingId, mlopsNodes],
  );

  return (
    <section className={`relative flex min-h-0 flex-col bg-transparent ${embedded ? "" : "flex-1"}`}>
      {!embedded && (
        <div className="flex items-center justify-between border-b border-white/8 px-3 py-2 text-[10px] uppercase tracking-widest text-slate-500">
          <span>Campus topology</span>
          <div className="flex items-center gap-3">
            <span className={snapshot ? "text-emerald-400" : "text-slate-600"}>
              {snapshot ? `${snapshot.active_rooms} sensors · ${snapshot.campus_load_kw} kW` : "no stream"}
            </span>
            <button
              type="button"
              onClick={() => setMode((m) => (m === "3d" ? "2d" : "3d"))}
              className="rounded border border-white/10 px-2 py-0.5 text-[9px] hover:border-cyan-400/30"
            >
              {mode === "3d" ? "3D" : "2D"}
            </button>
          </div>
        </div>
      )}

      <div className={`relative overflow-hidden ${embedded ? "h-[280px]" : "min-h-[420px] flex-1"}`}>
        {mode === "2d" && (
          <CytoscapeGraph
            nodes={nodes}
            edges={edges}
            selectedId={selected?.id}
            onSelect={setSelected}
          />
        )}
        {mode === "3d" && (
          <CommandCenter3DGraph
            nodes={nodes}
            edges={edges}
            drift={drift}
            mlops={mlops}
            selectedId={selected?.id}
            onSelect={setSelected}
            embedded
            liveIntensity={liveIntensity}
          />
        )}

        {/* Status legend */}
        <div className="hud-panel pointer-events-none absolute right-2 top-2 flex flex-col gap-1 p-1.5 font-mono text-[8px] text-slate-400">
          {(["active", "warning", "anomaly", "offline"] as NodeStatus[]).map((s) => (
            <span key={s} className="flex items-center gap-1">
              <span
                className="inline-block h-1.5 w-1.5 rounded-full shadow-[0_0_6px_currentColor]"
                style={{ background: STATUS_COLOR[s], color: STATUS_COLOR[s] }}
              />
              {STATUS_LABEL[s]}
            </span>
          ))}
        </div>

        {!embedded && (
          <div className="pointer-events-none absolute bottom-2 left-2 right-2 flex flex-wrap gap-1 text-[9px] text-slate-600">
            {(Object.keys(LAYER_LABELS) as (keyof typeof LAYER_LABELS)[]).map((layer) => (
              <span key={layer} className="rounded border border-white/8 bg-slate-950/80 px-1.5 py-0.5">
                {LAYER_LABELS[layer]}
              </span>
            ))}
          </div>
        )}
      </div>

      {selected && (
        <div className="hud-panel-active border-x-0 border-b-0 px-4 py-2 font-mono text-xs">
          <span className="hud-led text-sm">{selected.label}</span>
          <span className="mx-2 text-slate-600">·</span>
          <span className="text-slate-400">{LAYER_LABELS[selected.layer]}</span>
          {selected.status && selected.status !== "idle" && (
            <>
              <span className="mx-2 text-slate-600">·</span>
              <span style={{ color: STATUS_COLOR[selected.status] }}>{STATUS_LABEL[selected.status]}</span>
            </>
          )}
          {selected.metric && <span className="ml-2 text-slate-500">{selected.metric}</span>}
        </div>
      )}
    </section>
  );
}

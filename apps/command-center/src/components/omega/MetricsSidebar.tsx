import { AlertTriangle } from "lucide-react";
import type { CommandCenterMetrics } from "../../hooks/useCommandCenterData";
import type { DriftSummary } from "../../hooks/useDrift";
import type { AnomalyState } from "../../hooks/useAnomaly";
import type { HorizonxSnapshot } from "../../types/horizonx";
import type { MlMetricsSnapshot } from "../../hooks/useMlMetrics";
import { LiveTimelineChart } from "./LiveTimelineChart";
import { AnomalyPanel } from "./AnomalyPanel";

interface MetricsSidebarProps {
  metrics: CommandCenterMetrics;
  snapshot: HorizonxSnapshot | null;
  drift: DriftSummary | null;
  anomaly: AnomalyState;
  mlMetrics?: MlMetricsSnapshot;
  /** Compact mode for executive layout (no duplicate KPIs). */
  compact?: boolean;
}

const DRIFT_COLOR: Record<string, string> = {
  none: "text-emerald-400 border-emerald-500/30 bg-emerald-500/10",
  moderate: "text-amber-400 border-amber-500/30 bg-amber-500/10",
  significant: "text-red-400 border-red-500/30 bg-red-500/10",
  insufficient_data: "text-slate-400 border-slate-500/30 bg-slate-500/10",
};

export function MetricsSidebar({
  snapshot,
  drift,
  anomaly,
  compact = false,
}: MetricsSidebarProps) {
  const buildings = (snapshot?.buildings ?? []).slice(0, 5);

  return (
    <section className="grid gap-3 lg:grid-cols-2">
      <div className="rounded-lg border border-white/8 bg-slate-950/30 p-3">
        <p className="mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
          Campus load timeline
        </p>
        <LiveTimelineChart timeline={snapshot?.timeline ?? []} height={120} />
        {snapshot && (
          <p className="mt-1 text-[9px] text-slate-600">
            {snapshot.total_messages} messages · {snapshot.mqtt_ready ? "stream active" : "idle"}
          </p>
        )}
      </div>

      <div className="space-y-3">
        {buildings.length > 0 && (
          <div className="rounded-lg border border-white/8 bg-slate-950/30 p-3">
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              Load by zone
            </p>
            {buildings.map((b) => (
              <div key={b.id} className="flex justify-between border-b border-white/5 py-1 text-xs last:border-0">
                <span className="truncate text-slate-400" title={b.full_name}>
                  {b.name}
                </span>
                <span className="font-mono tabular-nums text-cyan-300">{b.kw.toFixed(1)} kW</span>
              </div>
            ))}
          </div>
        )}

        <div className="rounded-lg border border-white/8 bg-slate-950/30 p-3">
          <p className="mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
            Anomaly detection
          </p>
          <AnomalyPanel anomaly={anomaly} />
        </div>

        {!compact && (
          <div className="rounded-lg border border-white/8 bg-slate-950/30 p-3">
            <p className="mb-2 flex items-center gap-1 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              <AlertTriangle className="h-3 w-3" /> Forecast drift (PSI)
            </p>
            {drift?.enabled ? (
              <div
                className={`rounded border px-2 py-1.5 text-xs ${DRIFT_COLOR[drift.overall_status] ?? DRIFT_COLOR.insufficient_data}`}
              >
                <div className="flex justify-between">
                  <span className="uppercase">{drift.overall_status.replace("_", " ")}</span>
                  <span className="font-mono">max {drift.max_psi.toFixed(3)}</span>
                </div>
              </div>
            ) : (
              <p className="text-[10px] text-slate-600">Drift monitor unavailable</p>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

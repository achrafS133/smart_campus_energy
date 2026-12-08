import type { CommandCenterMetrics } from "../../hooks/useCommandCenterData";
import type { MlMetricsSnapshot } from "../../hooks/useMlMetrics";

interface FlowStatusBarProps {
  flowStatus: "stable" | "degraded" | "offline";
  metrics: CommandCenterMetrics;
  onlineServices: number;
  mlMetrics?: MlMetricsSnapshot;
}

const FLOW_COPY = {
  stable: "Operational — all systems nominal",
  degraded: "Partial — check IoT stream",
  offline: "Offline — restart services",
};

export function FlowStatusBar({ flowStatus, metrics, onlineServices, mlMetrics }: FlowStatusBarProps) {
  const dot =
    flowStatus === "stable"
      ? "bg-emerald-400 shadow-[0_0_8px_#34d399]"
      : flowStatus === "degraded"
        ? "bg-amber-400 shadow-[0_0_8px_#fbbf24]"
        : "bg-red-500 shadow-[0_0_10px_#ef4444]";

  const flowPanelClass =
    flowStatus === "stable"
      ? "border-emerald-400/35 bg-emerald-950/20"
      : flowStatus === "degraded"
        ? "border-amber-400/35 bg-amber-950/15"
        : "border-red-500/40 bg-red-950/20";

  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-white/8 bg-slate-950/60 px-4 py-3 backdrop-blur-md">
      <div className="flex items-center gap-3">
        <span className="font-display text-lg font-bold tracking-wide text-white">
          CAMPUS <span className="text-gold">Ω</span>
        </span>
        <span className="hidden text-xs text-slate-500 sm:inline">
          Executive Dashboard · UM6P Benguerir
        </span>
      </div>

      <div className={`flex items-center gap-2 rounded-lg border px-3 py-1.5 ${flowPanelClass}`}>
        <span className={`h-2 w-2 rounded-full ${dot} animate-pulse`} />
        <span className="text-xs text-slate-100">{FLOW_COPY[flowStatus]}</span>
      </div>

      <div className="flex flex-wrap gap-4 text-xs text-slate-400">
        <span>
          Load{" "}
          <strong className="tabular-nums text-white">
            {metrics.campusLoadKw != null ? `${metrics.campusLoadKw.toFixed(1)} kW` : "—"}
          </strong>
        </span>
        <span>
          Rooms <strong className="tabular-nums text-white">{metrics.activeRooms ?? "—"}</strong>
        </span>
        <span>
          WAPE <strong className="text-emerald-300">{metrics.wape}</strong>
        </span>
        {mlMetrics?.loaded && mlMetrics.predictionsTotal != null && (
          <span>
            Pred <strong className="tabular-nums text-white">{Math.round(mlMetrics.predictionsTotal)}</strong>
          </span>
        )}
        <span>
          Services <strong className="tabular-nums text-white">{onlineServices}/5</strong>
        </span>
        <span className="text-slate-600">
          {metrics.lastUpdated.toLocaleTimeString("fr-FR", {
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
          })}
        </span>
      </div>
    </header>
  );
}

import { Activity, AlertTriangle, Cpu, Radio, TrendingUp, Zap } from "lucide-react";
import type { CommandCenterMetrics } from "../../hooks/useCommandCenterData";
import type { DriftSummary } from "../../hooks/useDrift";
import type { MlMetricsSnapshot } from "../../hooks/useMlMetrics";

interface ExecutiveKpiRowProps {
  metrics: CommandCenterMetrics;
  campusLoadKw: number | null;
  activeRooms: number | null;
  mlMetrics?: MlMetricsSnapshot;
  drift: DriftSummary | null;
}

function KpiCard({
  label,
  value,
  sub,
  icon,
  accent = "cyan",
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ReactNode;
  accent?: "cyan" | "emerald" | "amber" | "violet";
}) {
  const accentClass = {
    cyan: "border-cyan-400/20 bg-cyan-950/25",
    emerald: "border-emerald-400/20 bg-emerald-950/20",
    amber: "border-amber-400/20 bg-amber-950/20",
    violet: "border-violet-400/20 bg-violet-950/20",
  }[accent];

  return (
    <div className={`rounded-lg border p-3 backdrop-blur-sm ${accentClass}`}>
      <p className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-widest text-slate-500">
        {icon}
        {label}
      </p>
      <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-white">{value}</p>
      {sub && <p className="mt-0.5 text-[10px] text-slate-500">{sub}</p>}
    </div>
  );
}

export function ExecutiveKpiRow({
  metrics,
  campusLoadKw,
  activeRooms,
  mlMetrics,
  drift,
}: ExecutiveKpiRowProps) {
  const driftLabel =
    drift?.enabled && drift.overall_status !== "insufficient_data"
      ? drift.max_psi.toFixed(3)
      : "—";
  const driftSub =
    drift?.enabled && drift.overall_status !== "insufficient_data"
      ? drift.overall_status.replace("_", " ")
      : "monitor off";

  return (
    <section className="grid grid-cols-2 gap-2 px-4 py-3 sm:grid-cols-3 lg:grid-cols-6">
      <KpiCard
        label="WAPE"
        value={metrics.wape}
        sub="gate < 3 %"
        icon={<TrendingUp className="h-3.5 w-3.5 text-emerald-400" />}
        accent="emerald"
      />
      <KpiCard
        label="Campus load"
        value={campusLoadKw != null ? `${campusLoadKw.toFixed(1)} kW` : "—"}
        sub="total campus"
        icon={<Activity className="h-3.5 w-3.5 text-cyan-400" />}
      />
      <KpiCard
        label="Predictions"
        value={mlMetrics?.loaded && mlMetrics.predictionsTotal != null ? Math.round(mlMetrics.predictionsTotal) : "—"}
        sub="forecast API"
        icon={<Cpu className="h-3.5 w-3.5 text-violet-400" />}
        accent="violet"
      />
      <KpiCard
        label="Anomalies"
        value={mlMetrics?.loaded ? (mlMetrics.anomaliesDetected ?? 0) : "—"}
        sub="Isolation Forest"
        icon={<AlertTriangle className="h-3.5 w-3.5 text-amber-400" />}
        accent="amber"
      />
      <KpiCard
        label="Drift PSI"
        value={driftLabel}
        sub={driftSub}
        icon={<Zap className="h-3.5 w-3.5 text-amber-400" />}
        accent="amber"
      />
      <KpiCard
        label="Rooms live"
        value={activeRooms ?? "—"}
        sub="IoT sensors"
        icon={<Radio className="h-3.5 w-3.5 text-cyan-400" />}
      />
    </section>
  );
}

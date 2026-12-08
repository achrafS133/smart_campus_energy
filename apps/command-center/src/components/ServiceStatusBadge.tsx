import type { HealthStatus } from "../services/healthCheck";
import { statusBg, statusLabel } from "../services/healthCheck";

interface ServiceStatusBadgeProps {
  status: HealthStatus;
  latencyMs?: number;
  compact?: boolean;
}

export function ServiceStatusBadge({
  status,
  latencyMs,
  compact = false,
}: ServiceStatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-md border px-2.5 py-1 text-2xs font-semibold uppercase tracking-[0.1em] ${statusBg(status)}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          status === "up"
            ? "bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.6)]"
            : status === "down"
              ? "bg-red-400"
              : status === "checking"
                ? "bg-amber-400 animate-pulse-soft"
                : "bg-slate-400"
        }`}
      />
      {statusLabel(status)}
      {!compact && latencyMs != null && status === "up" ? (
        <span className="normal-case font-normal text-slate-400">{latencyMs}ms</span>
      ) : null}
    </span>
  );
}

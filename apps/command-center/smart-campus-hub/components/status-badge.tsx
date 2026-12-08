"use client"

import { cn } from "@/lib/utils"
import { useToolHealth } from "@/hooks/use-health"
import type { HealthStatus } from "@/lib/registry"

const CONFIG: Record<HealthStatus, { label: string; dot: string; text: string; ring: string; pulse?: boolean }> = {
  online: { label: "En ligne", dot: "bg-online", text: "text-online", ring: "border-online/30 bg-online/10", pulse: true },
  degraded: { label: "Dégradé", dot: "bg-degraded", text: "text-degraded", ring: "border-degraded/30 bg-degraded/10" },
  offline: { label: "Hors ligne", dot: "bg-offline", text: "text-offline", ring: "border-offline/30 bg-offline/10" },
  unknown: { label: "Inconnu", dot: "bg-muted-foreground", text: "text-muted-foreground", ring: "border-border bg-secondary/40" },
}

export function StatusBadge({ id, latency, className }: { id: string; latency?: boolean; className?: string }) {
  const health = useToolHealth(id)
  const cfg = CONFIG[health.status]

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium",
        cfg.ring,
        cfg.text,
        className,
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", cfg.dot)} style={cfg.pulse ? { animation: "pulse-ring 2s infinite" } : undefined} />
      {cfg.label}
      {latency && health.latencyMs != null && health.status !== "offline" && (
        <span className="text-muted-foreground">· {health.latencyMs}ms</span>
      )}
    </span>
  )
}

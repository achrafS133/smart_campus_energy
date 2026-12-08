"use client"

import { useHealth } from "@/hooks/use-health"
import { useProfile } from "@/hooks/use-profile"
import { getToolsByProfile, chatbot, profiles } from "@/lib/registry"
import { ProgressRing } from "@/components/progress-ring"

export function MetricsStrip() {
  const { profile } = useProfile()
  const { health, scanCount } = useHealth()

  const profileTools = getToolsByProfile(profile)
  const ids = [chatbot.id, ...profileTools.map((t) => t.id)]
  const total = ids.length
  const online = ids.filter((id) => health[id]?.status === "online").length
  const profileName = profiles.find((p) => p.id === profile)?.name ?? profile

  const items = [
    { label: "Stack active",  value: profileName,              ring: total,               max: total, color: "#c9a227", ringLabel: profileTools.length.toString() },
    { label: "Services",      value: `${total} services`,      ring: total,               max: total, color: "#38bdf8", ringLabel: total.toString() },
    { label: "En ligne",      value: `${online}/${total}`,     ring: online,              max: total, color: "#22c55e", ringLabel: `${Math.round((online / total) * 100)}%` },
    { label: "Scans",         value: `${scanCount} exécutés`,  ring: (scanCount % 10) + 1,max: 10,    color: "#60a5fa", ringLabel: scanCount.toString() },
  ]

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
      {items.map((item) => (
        <div
          key={item.label}
          className="flex items-center gap-4 rounded-2xl border border-border glass-panel p-4 transition-all duration-300 hover:border-gold/25 hover:shadow-[0_0_24px_-10px_rgba(201,162,39,0.2)]"
        >
          <ProgressRing value={item.ring} max={item.max} color={item.color} label={item.ringLabel} />
          <div className="min-w-0">
            <p className="text-[11px] uppercase tracking-[0.16em] text-muted-foreground">{item.label}</p>
            <p className="truncate font-display text-sm font-semibold text-foreground">{item.value}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

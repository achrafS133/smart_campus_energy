"use client"

import { useMemo } from "react"
import { useHealth } from "@/hooks/use-health"
import { useProfile } from "@/hooks/use-profile"
import { chatbot, getToolsByProfile, profiles } from "@/lib/registry"

export function EditorialMetricsBar() {
  const { profile } = useProfile()
  const { health } = useHealth()

  const profileTools = getToolsByProfile(profile)
  const ids = [chatbot.id, ...profileTools.map((t) => t.id)]
  const total = ids.length
  const online = ids.filter((id) => health[id]?.status === "online").length
  const checking = ids.filter((id) => health[id]?.status === "unknown").length
  const healthPct = total > 0 ? Math.round((online / total) * 100) : 0
  const profileName = profiles.find((p) => p.id === profile)?.name ?? profile

  const metrics = useMemo(
    () => [
      { value: String(total).padStart(2, "0"), label: "Services" },
      { value: String(online).padStart(2, "0"), label: "En ligne" },
      { value: `${healthPct}%`, label: "Opérationnel" },
      { value: profileName.split(" ")[0], label: "Stack actif" },
    ],
    [total, online, healthPct, profileName],
  )

  return (
    <div id="stack" className="scroll-mt-28 border-y border-border/60">
      <div className="grid grid-cols-2 divide-x divide-border/60 lg:grid-cols-4">
        {metrics.map((m) => (
          <div
            key={m.label}
            className="group px-6 py-10 transition-colors duration-500 hover:bg-white/[0.02] sm:px-10 lg:py-14"
          >
            <p className="font-display text-4xl font-light tracking-tight text-foreground transition-colors duration-500 group-hover:text-gold-bright lg:text-5xl">
              {m.value}
            </p>
            <p className="mt-3 text-[10px] font-semibold uppercase tracking-[0.32em] text-gold-bright">
              {m.label}
            </p>
          </div>
        ))}
      </div>
      {checking > 0 ? (
        <p className="border-t border-border/40 py-2 text-center text-[10px] uppercase tracking-[0.25em] text-muted-foreground">
          {checking} service{checking > 1 ? "s" : ""} en vérification
        </p>
      ) : null}
    </div>
  )
}

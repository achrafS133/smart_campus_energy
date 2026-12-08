"use client"

import { Check, Layers3 } from "lucide-react"
import { cn } from "@/lib/utils"
import { profiles, getToolsByProfile } from "@/lib/registry"
import { useProfile } from "@/hooks/use-profile"

const ACCENT: Record<string, { active: string; chip: string; text: string }> = {
  gold: {
    active: "border-gold/50 glow-gold",
    chip: "bg-gold/12 border-gold/35",
    text: "text-gold-bright",
  },
  cyan: {
    active: "border-cyan/50 shadow-[0_0_28px_-8px_rgba(34,211,238,0.35)]",
    chip: "bg-cyan/10 border-cyan/30",
    text: "text-cyan",
  },
  blue: {
    active: "border-cobalt/50 glow-cobalt",
    chip: "bg-cobalt/10 border-cobalt/30",
    text: "text-cobalt-bright",
  },
}

export function ProfileSwitcher() {
  const { profile, setProfile } = useProfile()

  return (
    <div className="grid gap-4 md:grid-cols-3">
      {profiles.map((p) => {
        const active = profile === p.id
        const accent = ACCENT[p.accent]
        const count = getToolsByProfile(p.id).length
        return (
          <button
            key={p.id}
            type="button"
            onClick={() => setProfile(p.id)}
            aria-pressed={active}
            className={cn(
              "group relative flex flex-col rounded-2xl border glass-panel p-5 text-left transition-all duration-300 hover:-translate-y-0.5",
              active ? accent.active : "border-border hover:border-gold/20",
            )}
          >
            <div className="mb-4 flex items-center justify-between">
              <span className={cn("grid h-11 w-11 place-items-center rounded-xl border", accent.chip)}>
                <Layers3 className={cn("h-5 w-5", accent.text)} />
              </span>
              <span
                className={cn(
                  "grid h-6 w-6 place-items-center rounded-full border transition-all",
                  active ? cn(accent.chip, "opacity-100") : "border-border opacity-30",
                )}
              >
                {active && <Check className={cn("h-3.5 w-3.5", accent.text)} />}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-display text-base font-bold text-foreground">{p.name}</h3>
              <span className={cn("rounded-md border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider", accent.chip, accent.text)}>
                {p.label}
              </span>
            </div>
            <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">{p.description}</p>
            <p className="mt-4 text-xs text-muted-foreground">
              <span className={cn("font-bold", accent.text)}>{count}</span> services
            </p>
          </button>
        )
      })}
    </div>
  )
}

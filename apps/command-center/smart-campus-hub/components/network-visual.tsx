"use client"

import { Boxes, Cpu, Bot, Server, Wifi } from "lucide-react"
import type { LucideIcon } from "lucide-react"

const NODES: { label: string; icon: LucideIcon; color: string; angle: number }[] = [
  { label: "IoT", icon: Wifi, color: "#22d3ee", angle: -90 },
  { label: "ML", icon: Cpu, color: "#8b5cf6", angle: -18 },
  { label: "API", icon: Server, color: "#0176d3", angle: 54 },
  { label: "AI", icon: Bot, color: "#f0d060", angle: 126 },
  { label: "Ops", icon: Boxes, color: "#2fce8f", angle: 198 },
]

const RADIUS = 38 // % of container

export function NetworkVisual() {
  return (
    <div className="relative mx-auto aspect-square w-full max-w-md">
      {/* connection lines */}
      <svg viewBox="0 0 100 100" className="absolute inset-0 h-full w-full" aria-hidden>
        {NODES.map((n) => {
          const rad = (n.angle * Math.PI) / 180
          const x = 50 + RADIUS * Math.cos(rad)
          const y = 50 + RADIUS * Math.sin(rad)
          return (
            <line
              key={n.label}
              x1="50"
              y1="50"
              x2={x}
              y2={y}
              stroke={n.color}
              strokeWidth="0.4"
              strokeDasharray="1.5 1.5"
              opacity="0.5"
            />
          )
        })}
      </svg>

      {/* rotating orbit rings */}
      <div className="absolute inset-[8%] rounded-full border border-border/50" style={{ animation: "orbit-spin 40s linear infinite" }} />
      <div className="absolute inset-[20%] rounded-full border border-gold/20" style={{ animation: "orbit-spin 28s linear infinite reverse" }} />

      {/* center hub */}
      <div className="absolute left-1/2 top-1/2 flex h-[26%] w-[26%] -translate-x-1/2 -translate-y-1/2 flex-col items-center justify-center rounded-full border border-gold/40 bg-gold/10 text-center backdrop-blur-sm">
        <span className="font-display text-xs font-bold text-gold-bright sm:text-sm">HUB</span>
        <span className="text-[8px] uppercase tracking-widest text-muted-foreground sm:text-[9px]">Campus</span>
      </div>

      {/* nodes */}
      {NODES.map((n) => {
        const rad = (n.angle * Math.PI) / 180
        const x = 50 + RADIUS * Math.cos(rad)
        const y = 50 + RADIUS * Math.sin(rad)
        const Icon = n.icon
        return (
          <div
            key={n.label}
            className="absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center gap-1"
            style={{ left: `${x}%`, top: `${y}%` }}
          >
            <span
              className="grid h-11 w-11 place-items-center rounded-xl border backdrop-blur-sm"
              style={{ borderColor: `${n.color}55`, backgroundColor: `${n.color}1a`, boxShadow: `0 0 20px -6px ${n.color}` }}
            >
              <Icon className="h-5 w-5" style={{ color: n.color }} />
            </span>
            <span className="text-[10px] font-medium text-muted-foreground">{n.label}</span>
          </div>
        )
      })}
    </div>
  )
}

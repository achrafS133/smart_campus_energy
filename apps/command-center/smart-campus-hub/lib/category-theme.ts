import type { Category } from "@/lib/registry"

interface CategoryStyle {
  border: string
  text: string
  chipBg: string
  glow: string
  color: string
}

export const CATEGORY_THEME: Record<Category, CategoryStyle> = {
  monitoring: {
    border: "border-t-cobalt",
    text: "text-cobalt-bright",
    chipBg: "bg-cobalt/10 border-cobalt/30",
    glow: "hover:shadow-[0_0_32px_-8px_rgba(1,118,211,0.4)]",
    color: "#0176d3",
  },
  "ml-apis": {
    border: "border-t-[#a78bfa]",
    text: "text-[#c4b5fd]",
    chipBg: "bg-violet-500/10 border-violet-500/30",
    glow: "hover:shadow-[0_0_32px_-8px_rgba(167,139,250,0.35)]",
    color: "#a78bfa",
  },
  "iot-stream": {
    border: "border-t-cyan",
    text: "text-cyan",
    chipBg: "bg-cyan/10 border-cyan/30",
    glow: "hover:shadow-[0_0_32px_-8px_rgba(34,211,238,0.35)]",
    color: "#22d3ee",
  },
  docs: {
    border: "border-t-gold",
    text: "text-gold-bright",
    chipBg: "bg-gold/10 border-gold/30",
    glow: "hover:shadow-[0_0_32px_-8px_rgba(201,162,39,0.35)]",
    color: "#c9a227",
  },
}

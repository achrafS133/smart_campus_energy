import { ArrowUpRight } from "lucide-react"
import { cn } from "@/lib/utils"
import type { Tool } from "@/lib/registry"
import { categoryLabel } from "@/lib/registry"
import { CATEGORY_THEME } from "@/lib/category-theme"
import { ToolIcon } from "@/components/tool-icon"
import { StatusBadge } from "@/components/status-badge"

export function ToolCard({ tool }: { tool: Tool }) {
  const theme = CATEGORY_THEME[tool.category]

  return (
    <a
      href={tool.url}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        "shine group relative flex flex-col overflow-hidden rounded-2xl border border-t-2 glass-panel p-5 transition-all duration-300",
        "hover:-translate-y-1 hover:border-gold/25",
        theme.border,
        theme.glow,
      )}
    >
      <div className="mb-4 flex items-start justify-between gap-3">
        <div className={cn("grid h-12 w-12 shrink-0 place-items-center rounded-xl border transition-transform duration-300 group-hover:scale-105", theme.chipBg)}>
          <ToolIcon name={tool.icon} className={cn("h-5 w-5", theme.text)} />
        </div>
        <StatusBadge id={tool.id} />
      </div>

      <h3 className="font-display text-base font-bold text-foreground transition-colors group-hover:text-gold-bright">
        {tool.name}
      </h3>
      <p className="mt-1 font-mono text-[10px] text-muted-foreground">localhost:{tool.port}</p>
      <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">{tool.description}</p>

      <div className="mt-4 flex items-center justify-between border-t border-white/[0.06] pt-4">
        <span className={cn("text-[10px] font-bold uppercase tracking-[0.14em]", theme.text)}>
          {categoryLabel(tool.category)}
        </span>
        <span className="inline-flex items-center gap-1 text-sm font-semibold text-muted-foreground transition-all group-hover:gap-2 group-hover:text-gold-bright">
          Accéder
          <ArrowUpRight className="h-4 w-4" />
        </span>
      </div>
    </a>
  )
}

"use client"

import { useProfile } from "@/hooks/use-profile"
import { categories, getToolsByCategory, type Category } from "@/lib/registry"
import { CATEGORY_THEME } from "@/lib/category-theme"
import { ToolCard } from "@/components/tool-card"
import { cn } from "@/lib/utils"

export function ToolSections({ only }: { only?: Category[] }) {
  const { profile } = useProfile()
  const list = categories.filter((c) => (only ? only.includes(c.id) : true))

  return (
    <div className="flex flex-col gap-12">
      {list.map((cat) => {
        const tools = getToolsByCategory(cat.id, profile)
        if (tools.length === 0) return null
        const theme = CATEGORY_THEME[cat.id]
        return (
          <section key={cat.id}>
            <div className="mb-5 flex items-center gap-3">
              <span className={cn("h-6 w-1 rounded-full")} style={{ backgroundColor: theme.color }} />
              <div>
                <h2 className="font-display text-lg font-semibold text-foreground">{cat.label}</h2>
                <p className="text-xs text-muted-foreground">{cat.description}</p>
              </div>
              <span className="ml-auto rounded-full border border-border bg-secondary/40 px-2.5 py-1 text-xs text-muted-foreground">
                {tools.length}
              </span>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {tools.map((tool) => (
                <ToolCard key={`${tool.id}-${tool.port}`} tool={tool} />
              ))}
            </div>
          </section>
        )
      })}
    </div>
  )
}

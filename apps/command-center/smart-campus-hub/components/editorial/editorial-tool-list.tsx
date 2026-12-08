"use client"

import { getToolsByCategory, type Category, type Tool } from "@/lib/registry"
import { useProfile } from "@/hooks/use-profile"
import { StatusBadge } from "@/components/status-badge"

export function EditorialToolList({ category }: { category: Category }) {
  const { profile } = useProfile()
  const tools = getToolsByCategory(category, profile)

  if (tools.length === 0) return null

  return (
    <div className="mt-12 border-t border-border/60">
      <p className="py-4 text-[10px] font-semibold uppercase tracking-[0.32em] text-muted-foreground">
        Services
      </p>
      <ul>
        {tools.map((tool: Tool) => (
          <li key={tool.id} className="border-b border-border/40 last:border-b-0">
            <a
              href={tool.url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex items-center gap-6 py-4 transition-colors duration-300 hover:text-gold-bright"
            >
              <span className="w-8 shrink-0 font-mono text-[10px] text-muted-foreground transition-colors group-hover:text-gold-bright">
                →
              </span>
              <div className="min-w-0 flex-1">
                <span className="block text-sm font-medium text-foreground transition-colors group-hover:text-gold-bright">
                  {tool.name}
                </span>
                {tool.port ? (
                  <span className="mt-0.5 block font-mono text-[10px] text-muted-foreground">
                    localhost:{tool.port}
                  </span>
                ) : null}
              </div>
              <StatusBadge id={tool.id} latency />
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}

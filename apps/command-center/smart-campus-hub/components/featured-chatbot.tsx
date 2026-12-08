import { ArrowUpRight, Sparkles } from "lucide-react"
import { chatbot } from "@/lib/registry"
import { ToolIcon } from "@/components/tool-icon"
import { StatusBadge } from "@/components/status-badge"

export function FeaturedChatbot() {
  return (
    <div className="shine relative overflow-hidden rounded-3xl border-2 border-gold/35 glass-panel glow-gold p-6 md:p-8">
      <div
        aria-hidden
        className="absolute right-0 top-0 h-72 w-72 rounded-full blur-3xl opacity-50"
        style={{ background: "radial-gradient(circle, rgba(201,162,39,0.22), transparent 70%)" }}
      />
      <div
        aria-hidden
        className="absolute -left-16 bottom-0 h-56 w-56 rounded-full blur-3xl opacity-30"
        style={{ background: "radial-gradient(circle, rgba(1,118,211,0.2), transparent 70%)" }}
      />

      <div className="relative flex flex-col gap-8 lg:flex-row lg:items-center lg:justify-between">
        <div className="max-w-2xl">
          <div className="mb-5 flex flex-wrap items-center gap-3">
            <span className="grid h-14 w-14 place-items-center rounded-2xl border border-gold/40 bg-gradient-to-br from-gold/20 to-cobalt/10">
              <ToolIcon name={chatbot.icon} className="h-7 w-7 text-gold-bright" />
            </span>
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-gold/35 bg-gold/10 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-gold-bright">
                <Sparkles className="h-3 w-3" /> Solution phare
              </span>
              <StatusBadge id={chatbot.id} latency className="ml-2 mt-1" />
            </div>
          </div>

          <h2 className="font-display text-3xl font-extrabold tracking-tight text-foreground md:text-4xl">
            {chatbot.name}
          </h2>
          <p className="mt-2 text-base font-semibold text-gold-bright">{chatbot.tagline}</p>
          <p className="mt-3 leading-relaxed text-muted-foreground">{chatbot.description}</p>

          <div className="mt-5 flex flex-wrap gap-2">
            {chatbot.tags.map((tag) => (
              <span
                key={tag}
                className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1 text-xs font-medium text-secondary-foreground"
              >
                {tag}
              </span>
            ))}
            <span className="rounded-lg bg-navy-soft px-3 py-1 font-mono text-xs text-gold-bright/80">
              localhost:{chatbot.port}
            </span>
          </div>
        </div>

        <div className="flex shrink-0 flex-col gap-3">
          <a href={chatbot.url} target="_blank" rel="noopener noreferrer" className="btn-gold group">
            Lancer le chatbot
            <ArrowUpRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
          </a>
          <p className="text-center text-[11px] text-muted-foreground">
            Multi-agent Graph-RAG · Analyse énergétique
          </p>
        </div>
      </div>
    </div>
  )
}

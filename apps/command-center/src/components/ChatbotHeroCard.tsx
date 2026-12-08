import type { ToolDefinition } from "../config/toolRegistry";
import type { HealthStatus } from "../services/healthCheck";
import { CampusNetworkVisual } from "./CampusNetworkVisual";
import { ServiceStatusBadge } from "./ServiceStatusBadge";

interface ChatbotHeroCardProps {
  tool: ToolDefinition;
  healthStatus: HealthStatus;
  latencyMs?: number;
  onOpen: () => void;
}

export function ChatbotHeroCard({
  tool,
  healthStatus,
  latencyMs,
  onOpen,
}: ChatbotHeroCardProps) {
  return (
    <article className="shine relative col-span-full overflow-hidden rounded-3xl border border-gold/35 bg-gradient-to-br from-navy-elevated/90 via-navy-card/80 to-navy-deep shadow-glow">
      {/* Animated border glow */}
      <div className="pointer-events-none absolute inset-0 rounded-3xl ring-1 ring-inset ring-gold/10" />
      <div className="pointer-events-none absolute -right-32 -top-32 h-80 w-80 animate-float rounded-full bg-brand/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-40 -left-20 h-72 w-72 animate-float-delayed rounded-full bg-gold/10 blur-3xl" />
      <div className="pointer-events-none absolute inset-0 bg-grid-subtle bg-grid opacity-15" />

      <div className="relative grid gap-8 p-8 lg:grid-cols-12 lg:items-center lg:p-10">
        <div className="space-y-6 lg:col-span-7">
          <div className="inline-flex items-center gap-3 rounded-full border border-gold/30 bg-gradient-to-r from-gold/15 to-brand/10 px-4 py-2">
            <span className="relative flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-gold opacity-60" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-gold" />
            </span>
            <span className="text-2xs font-bold uppercase tracking-[0.2em] text-gold-light">
              Solution phare · IA
            </span>
          </div>

          <div>
            <h2 className="font-display text-3xl font-extrabold tracking-tight text-white lg:text-5xl">
              {tool.name}
            </h2>
            {tool.subtitle ? (
              <p className="mt-3 text-lg font-medium text-gold-light">{tool.subtitle}</p>
            ) : null}
            <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-300 lg:text-base">
              {tool.description}
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={onOpen} className="btn-primary-gold">
              <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
                <path d="M8 5v14l11-7z" />
              </svg>
              Lancer le chatbot
            </button>
            <a
              href={tool.url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-secondary-outline"
            >
              Nouvel onglet
            </a>
          </div>

          <div className="flex flex-wrap gap-2">
            {["Graph-RAG", "Multi-agent", "Analyse campus", "UMI/UM6P"].map((tag) => (
              <span
                key={tag}
                className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1 text-2xs font-semibold text-slate-400"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>

        <div className="space-y-5 lg:col-span-5">
          <div className="hidden sm:block">
            <CampusNetworkVisual />
          </div>
          <div className="flex items-center justify-between gap-3">
            <ServiceStatusBadge status={healthStatus} latencyMs={latencyMs} />
          </div>
          <div className="rounded-2xl border border-white/[0.08] bg-navy-deep/60 p-5 backdrop-blur-md">
            <p className="text-2xs font-bold uppercase tracking-[0.15em] text-slate-500">
              Endpoint
            </p>
            <p className="mt-2 break-all rounded-lg bg-black/20 px-3 py-2 font-mono text-sm text-gold-light">
              {tool.url}
            </p>
          </div>
        </div>
      </div>
    </article>
  );
}

import type { MouseEvent } from "react";
import type { ToolDefinition } from "../config/toolRegistry";
import type { HealthStatus } from "../services/healthCheck";
import { ServiceStatusBadge } from "./ServiceStatusBadge";
import { ToolIcon } from "./ToolIcon";

const CATEGORY_CLASS: Record<string, string> = {
  monitoring: "category-monitoring",
  "ml-apis": "category-ml-apis",
  "iot-stream": "category-iot-stream",
  docs: "category-docs",
};

interface ToolCardProps {
  tool: ToolDefinition;
  healthStatus?: HealthStatus;
  latencyMs?: number;
  className?: string;
}

export function ToolCard({
  tool,
  healthStatus = "unknown",
  latencyMs,
  className = "",
}: ToolCardProps) {
  const catClass = CATEGORY_CLASS[tool.category] ?? "";

  function handleMouseMove(e: MouseEvent<HTMLElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 100;
    const y = ((e.clientY - rect.top) / rect.height) * 100;
    e.currentTarget.style.setProperty("--mouse-x", `${x}%`);
    e.currentTarget.style.setProperty("--mouse-y", `${y}%`);
  }

  return (
    <article
      className={`enterprise-card shine group flex flex-col p-6 ${catClass} ${className}`}
      onMouseMove={handleMouseMove}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-4">
          <div className="transition-transform duration-500 group-hover:scale-110 group-hover:rotate-3">
            <ToolIcon name={tool.icon} />
          </div>
          <div className="min-w-0 pt-0.5">
            <h3 className="font-display text-base font-bold tracking-tight text-white transition-colors group-hover:text-gold-light">
              {tool.name}
            </h3>
            {tool.port ? (
              <p className="mt-1 font-mono text-2xs text-slate-600">
                localhost:{tool.port}
              </p>
            ) : null}
          </div>
        </div>
        {tool.healthProxy ? (
          <ServiceStatusBadge status={healthStatus} latencyMs={latencyMs} compact />
        ) : null}
      </div>

      <p className="mt-4 flex-1 text-sm leading-relaxed text-slate-400 transition-colors group-hover:text-slate-300">
        {tool.description}
      </p>

      <div className="mt-5 flex items-center justify-between border-t border-white/[0.06] pt-4">
        <span className="rounded-md bg-white/[0.04] px-2 py-0.5 text-2xs font-semibold uppercase tracking-[0.1em] text-slate-500">
          {tool.category.replace("-", " · ")}
        </span>
        <a
          href={tool.url}
          target="_blank"
          rel="noopener noreferrer"
          className="group/link flex items-center gap-1.5 text-sm font-bold text-gold-light transition-all hover:gap-2.5"
        >
          Accéder
          <svg
            className="h-4 w-4 transition-transform group-hover/link:translate-x-1"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
          >
            <path d="M5 12h14M13 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </a>
      </div>
    </article>
  );
}

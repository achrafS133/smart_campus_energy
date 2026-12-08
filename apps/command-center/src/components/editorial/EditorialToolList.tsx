import type { ToolDefinition } from "../../config/toolRegistry";
import type { HealthStatus } from "../../services/healthCheck";
import { ServiceStatusBadge } from "../ServiceStatusBadge";

interface EditorialToolListProps {
  tools: ToolDefinition[];
  getHealth: (tool: ToolDefinition) => HealthStatus;
  getLatency: (tool: ToolDefinition) => number | undefined;
}

export function EditorialToolList({
  tools,
  getHealth,
  getLatency,
}: EditorialToolListProps) {
  if (tools.length === 0) return null;

  return (
    <div className="mt-12 border-t border-white/[0.08]">
      <p className="editorial-eyebrow py-4 !text-slate-600">Services</p>
      <ul>
        {tools.map((tool) => (
          <li key={tool.id} className="border-b border-white/[0.06] last:border-b-0">
            <a
              href={tool.url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex items-center gap-6 py-4 transition-colors duration-300 hover:text-gold-light"
            >
              <span className="w-8 shrink-0 font-mono text-[10px] text-slate-600 transition-colors group-hover:text-gold">
                →
              </span>
              <div className="min-w-0 flex-1">
                <span className="block text-sm font-medium text-white transition-colors group-hover:text-gold-light">
                  {tool.name}
                </span>
                {tool.port ? (
                  <span className="mt-0.5 block font-mono text-[10px] text-slate-600">
                    localhost:{tool.port}
                  </span>
                ) : null}
              </div>
              {tool.healthProxy ? (
                <ServiceStatusBadge
                  status={getHealth(tool)}
                  latencyMs={getLatency(tool)}
                  compact
                />
              ) : null}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

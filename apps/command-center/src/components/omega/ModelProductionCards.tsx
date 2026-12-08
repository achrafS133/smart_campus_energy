import { CheckCircle2, Shield } from "lucide-react";
import type { CommandCenterMetrics } from "../../hooks/useCommandCenterData";

interface ModelProductionCardsProps {
  metrics: CommandCenterMetrics;
}

const MODELS = [
  {
    id: "lgbm",
    name: "LightGBM Campus",
    role: "Load forecast",
    registry: "um6p-lightgbm-campus",
    version: "Production",
    wape: "2,07 %",
    wapeGate: "< 3 %",
    status: "active" as const,
  },
  {
    id: "if",
    name: "Isolation Forest",
    role: "Anomaly detection",
    registry: "um6p-anomaly-if",
    version: "Production",
    wape: null,
    wapeGate: null,
    status: "active" as const,
  },
];

export function ModelProductionCards({ metrics }: ModelProductionCardsProps) {
  const prodName = metrics.modelName?.replace(/^um6p-/, "") ?? "lightgbm-campus";

  return (
    <section className="space-y-2">
      <p className="text-[10px] font-semibold uppercase tracking-widest text-slate-500">
        Models in production
      </p>
      {MODELS.map((m) => (
        <article
          key={m.id}
          className="rounded-lg border border-white/8 bg-slate-950/50 p-3 backdrop-blur-sm"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="font-medium text-slate-100">{m.name}</p>
              <p className="text-[10px] text-slate-500">{m.role}</p>
            </div>
            <span className="flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[9px] uppercase text-emerald-400">
              <CheckCircle2 className="h-3 w-3" />
              {m.version}
            </span>
          </div>
          <dl className="mt-2 space-y-1 text-[10px]">
            <div className="flex justify-between text-slate-500">
              <dt>Registry</dt>
              <dd className="font-mono text-slate-400">{m.registry}</dd>
            </div>
            {m.id === "lgbm" && (
              <div className="flex justify-between text-slate-500">
                <dt>Deployed</dt>
                <dd className="font-mono text-slate-400">{prodName}</dd>
              </div>
            )}
            {m.wape && (
              <div className="flex justify-between">
                <dt className="text-slate-500">WAPE</dt>
                <dd className="font-mono text-emerald-400">
                  {m.wape}{" "}
                  <span className="text-slate-600">· gate {m.wapeGate}</span>
                </dd>
              </div>
            )}
            {m.id === "if" && (
              <div className="flex items-center gap-1 text-slate-500">
                <Shield className="h-3 w-3" />
                <span>Real-time scoring via forecast API</span>
              </div>
            )}
          </dl>
        </article>
      ))}
    </section>
  );
}

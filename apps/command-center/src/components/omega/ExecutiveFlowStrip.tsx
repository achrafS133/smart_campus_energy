import { ArrowRight, CheckCircle2, Circle, WifiOff } from "lucide-react";
import type { CommandCenterMetrics } from "../../hooks/useCommandCenterData";

export interface FlowStep {
  id: string;
  label: string;
  sub: string;
}

export const EXECUTIVE_FLOW: FlowStep[] = [
  { id: "sensors", label: "IoT Sensors", sub: "22 salles UM6P" },
  { id: "kafka", label: "Kafka", sub: "Event stream" },
  { id: "forecast", label: "ML Forecast", sub: "LightGBM + IF" },
  { id: "api", label: "Inference API", sub: "REST / metrics" },
  { id: "center", label: "Command Center", sub: "Live dashboard" },
];

interface ExecutiveFlowStripProps {
  metrics: CommandCenterMetrics;
  sseConnected: boolean;
  mqttReady?: boolean;
}

function stepStatus(
  stepId: string,
  metrics: CommandCenterMetrics,
  sseConnected: boolean,
  mqttReady?: boolean,
): "active" | "idle" | "offline" {
  switch (stepId) {
    case "sensors":
      return mqttReady || metrics.emqx === "up" ? "active" : metrics.emqx === "down" ? "offline" : "idle";
    case "kafka":
      if (mqttReady || metrics.kafka === "up") return "active";
      return metrics.kafka === "down" ? "offline" : "idle";
    case "forecast":
      return metrics.mlflow === "up" ? "active" : "idle";
    case "api":
      return metrics.api === "up" ? "active" : metrics.api === "down" ? "offline" : "idle";
    case "center":
      return sseConnected ? "active" : "idle";
    default:
      return "idle";
  }
}

const STATUS_STYLE = {
  active: {
    ring: "border-emerald-400/50 bg-emerald-500/10 shadow-[0_0_16px_rgba(52,211,153,0.2)]",
    icon: <CheckCircle2 className="h-4 w-4 text-emerald-400" />,
    pulse: true,
  },
  idle: {
    ring: "border-slate-600/40 bg-slate-900/50",
    icon: <Circle className="h-3 w-3 text-slate-500" />,
    pulse: false,
  },
  offline: {
    ring: "border-red-500/30 bg-red-950/30",
    icon: <WifiOff className="h-3.5 w-3.5 text-red-400" />,
    pulse: false,
  },
};

export function ExecutiveFlowStrip({ metrics, sseConnected, mqttReady }: ExecutiveFlowStripProps) {
  return (
    <section className="rounded-xl border border-white/8 bg-slate-950/40 p-4 backdrop-blur-sm">
      <p className="mb-4 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
        Data flow · campus energy pipeline
      </p>
      <div className="flex flex-wrap items-center justify-center gap-2 sm:gap-1">
        {EXECUTIVE_FLOW.map((step, i) => {
          const status = stepStatus(step.id, metrics, sseConnected, mqttReady);
          const style = STATUS_STYLE[status];
          return (
            <div key={step.id} className="flex items-center gap-2">
              <div
                className={`flex min-w-[100px] flex-col items-center rounded-lg border px-3 py-2.5 transition-all sm:min-w-[120px] ${style.ring} ${style.pulse ? "animate-pulse-slow" : ""}`}
              >
                <div className="mb-1">{style.icon}</div>
                <p className="text-center text-xs font-medium text-slate-100">{step.label}</p>
                <p className="text-center text-[9px] text-slate-500">{step.sub}</p>
              </div>
              {i < EXECUTIVE_FLOW.length - 1 && (
                <ArrowRight className="hidden h-4 w-4 shrink-0 text-cyan-600/60 sm:block" aria-hidden />
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}

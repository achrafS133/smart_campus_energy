import { ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";
import type { AnomalyState } from "../../hooks/useAnomaly";

interface AnomalyPanelProps {
  anomaly: AnomalyState;
}

/**
 * Live anomaly indicator — crimson glass HUD when IF model flags waste/leak.
 */
export function AnomalyPanel({ anomaly }: AnomalyPanelProps) {
  const { result, available } = anomaly;

  if (!available || !result) {
    return (
      <div className="hud-panel flex items-center gap-2 px-2 py-1.5 font-hud text-[11px] text-slate-500">
        <ShieldQuestion className="h-3.5 w-3.5 text-cyan-500/60" />
        Détection anomalies · en attente du flux
      </div>
    );
  }

  const isAnomaly = result.is_anomaly;

  if (isAnomaly) {
    return (
      <div className="hud-panel-crimson px-2 py-2 font-hud text-[11px] text-red-200">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 font-semibold uppercase tracking-wide">
            <ShieldAlert className="h-3.5 w-3.5" />
            Anomalie détectée
          </span>
          <span className="hud-led-error text-[10px]">score {result.anomaly_score.toFixed(3)}</span>
        </div>
        <p className="mt-0.5 text-[9px] text-red-300/70">
          seuil {result.threshold.toFixed(3)} · {result.model_name}
        </p>
      </div>
    );
  }

  return (
    <div className="hud-panel-active border-emerald-400/30 px-2 py-1.5 font-hud text-[11px] text-emerald-200">
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-1.5 font-semibold uppercase tracking-wide">
          <ShieldCheck className="h-3.5 w-3.5" />
          Charge normale
        </span>
        <span className="hud-led text-[10px] text-emerald-300">score {result.anomaly_score.toFixed(3)}</span>
      </div>
      <p className="mt-0.5 text-[9px] text-emerald-300/60">
        seuil {result.threshold.toFixed(3)} · {result.model_name}
      </p>
    </div>
  );
}

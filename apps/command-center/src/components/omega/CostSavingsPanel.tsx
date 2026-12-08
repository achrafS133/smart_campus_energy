import { Leaf, TrendingDown } from "lucide-react";
import { computeCostSavings } from "../../utils/costSavings";
import type { HorizonxSnapshot } from "../../types/horizonx";

interface CostSavingsPanelProps {
  campusLoadKw: number | null;
  snapshot: HorizonxSnapshot | null;
}

function fmt(n: number, digits = 0): string {
  return n.toLocaleString("fr-FR", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

export function CostSavingsPanel({ campusLoadKw, snapshot }: CostSavingsPanelProps) {
  const savings = computeCostSavings(campusLoadKw, snapshot?.timeline ?? []);

  return (
    <section className="rounded-lg border border-emerald-500/20 bg-emerald-950/15 p-3 backdrop-blur-sm">
      <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-widest text-emerald-400/90">
        <Leaf className="h-3.5 w-3.5" />
        Energy cost savings
      </p>

      <div className="mt-3 grid grid-cols-2 gap-3">
        <div>
          <p className="text-[9px] uppercase tracking-wider text-slate-500">Baseline</p>
          <p className="font-mono text-sm text-slate-300">{fmt(savings.baselineKwhDay)} kWh/day</p>
          <p className="text-[9px] text-slate-600">{fmt(savings.baselineKw, 0)} kW avg</p>
        </div>
        <div>
          <p className="text-[9px] uppercase tracking-wider text-slate-500">Current</p>
          <p className="font-mono text-sm text-cyan-300">{fmt(savings.currentKwhDay)} kWh/day</p>
          <p className="text-[9px] text-slate-600">{fmt(savings.currentKw, 1)} kW · {savings.source}</p>
        </div>
      </div>

      <div className="mt-3 flex items-end justify-between border-t border-emerald-500/15 pt-3">
        <div>
          <p className="flex items-center gap-1 text-[9px] uppercase tracking-wider text-slate-500">
            <TrendingDown className="h-3 w-3 text-emerald-400" />
            Reduction vs baseline
          </p>
          <p className="font-display text-2xl font-semibold text-emerald-300">
            {fmt(savings.savingsPct, 1)} %
          </p>
          <p className="text-[10px] text-slate-500">{fmt(savings.savingsKwhDay)} kWh/day saved</p>
        </div>
        <div className="text-right">
          <p className="text-[9px] uppercase tracking-wider text-slate-500">Est. MAD / month</p>
          <p className="font-mono text-xl font-semibold text-gold">{fmt(savings.savingsMadMonth)} MAD</p>
          <p className="text-[9px] text-slate-600">@ {savings.tariffMadKwh} MAD/kWh · {16}h/day</p>
        </div>
      </div>

      <p className="mt-2 text-[8px] leading-relaxed text-slate-600">
        Formula: savings = max(0, baseline_kW − current_kW) × {16}h × 30d × tariff.
        Baseline {fmt(savings.baselineKw, 0)} kW = pre-optimization campus average (UM6P demo).
      </p>
    </section>
  );
}

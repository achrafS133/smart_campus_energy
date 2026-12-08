import type { HorizonxTimelinePoint } from "../types/horizonx";

/**
 * UM6P campus energy cost & savings estimator (demo formula).
 *
 * Baseline: pre-optimization average campus load (kW) from operational study.
 * Current: live HorizonX snapshot or rolling timeline average.
 * Tariff: Morocco industrial approx — override via VITE_TARIFF_MAD_KWH.
 *
 * Daily kWh  = avg_kW × operational_hours
 * Savings    = max(0, baseline_kWh − current_kWh)
 * MAD/month  = savings_kWh_day × 30 × tariff
 */
export const BASELINE_KW = 920;
export const OPERATIONAL_HOURS = 16;
export const TARIFF_MAD_PER_KWH =
  Number(import.meta.env.VITE_TARIFF_MAD_KWH) || 1.2;

export interface CostSavingsResult {
  baselineKw: number;
  currentKw: number;
  baselineKwhDay: number;
  currentKwhDay: number;
  savingsKwhDay: number;
  savingsPct: number;
  savingsMadMonth: number;
  tariffMadKwh: number;
  source: "timeline" | "live" | "static";
}

export function computeCostSavings(
  campusLoadKw: number | null | undefined,
  timeline: HorizonxTimelinePoint[] = [],
): CostSavingsResult {
  let currentKw = campusLoadKw ?? BASELINE_KW * 0.91;
  let source: CostSavingsResult["source"] = campusLoadKw != null ? "live" : "static";

  if (timeline.length >= 3) {
    const avg = timeline.reduce((s, p) => s + p.kw, 0) / timeline.length;
    currentKw = avg;
    source = "timeline";
  }

  const baselineKwhDay = BASELINE_KW * OPERATIONAL_HOURS;
  const currentKwhDay = currentKw * OPERATIONAL_HOURS;
  const savingsKwhDay = Math.max(0, baselineKwhDay - currentKwhDay);
  const savingsPct = baselineKwhDay > 0 ? (savingsKwhDay / baselineKwhDay) * 100 : 0;
  const savingsMadMonth = savingsKwhDay * 30 * TARIFF_MAD_PER_KWH;

  return {
    baselineKw: BASELINE_KW,
    currentKw,
    baselineKwhDay,
    currentKwhDay,
    savingsKwhDay,
    savingsPct,
    savingsMadMonth,
    tariffMadKwh: TARIFF_MAD_PER_KWH,
    source,
  };
}

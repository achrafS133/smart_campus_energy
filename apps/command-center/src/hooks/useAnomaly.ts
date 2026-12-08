import { useCallback, useEffect, useRef, useState } from "react";
import type { HorizonxSnapshot } from "../types/horizonx";

/**
 * Real-time anomaly detection against the UM6P Isolation-Forest model.
 *
 * We derive the 16-feature `AnomalyFeatures` payload (see serving/main.py) from
 * the live HorizonX snapshot — campus load, lags/rolling stats from the rolling
 * timeline, calendar terms from the wall clock, and per-pole load shares from
 * the building breakdown — then POST it to `/api/ml/anomaly` (proxy → :8000).
 */
export interface AnomalyResult {
  is_anomaly: boolean;
  label: string;
  anomaly_score: number;
  threshold: number;
  detection_ts: string;
  model_name: string;
}

export interface AnomalyState {
  result: AnomalyResult | null;
  available: boolean;
  topBuildingId: string | null;
  lastUpdate: number | null;
}

const INITIAL: AnomalyState = { result: null, available: false, topBuildingId: null, lastUpdate: null };

function mean(xs: number[]): number {
  return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;
}
function std(xs: number[], mu: number): number {
  if (xs.length < 2) return 0;
  return Math.sqrt(xs.reduce((a, b) => a + (b - mu) ** 2, 0) / (xs.length - 1));
}

/** Build the AnomalyFeatures body from the live snapshot (best-effort, schema-valid). */
function buildFeatures(snap: HorizonxSnapshot) {
  const load = Math.max(0, snap.campus_load_kw ?? 0);
  const kwSeries = (snap.timeline ?? []).map((p) => p.kw).filter((v) => v >= 0);
  const last24 = kwSeries.slice(-24);
  const lag1h = kwSeries.length >= 2 ? kwSeries[kwSeries.length - 2] : load;
  const mu24 = last24.length ? mean(last24) : load;
  const sd24 = Math.max(0.001, std(last24, mu24));
  const residual = load - mu24;

  const now = new Date();
  const hour = now.getHours();
  const dow = now.getDay();

  // Per-pole shares from the live building breakdown.
  const byId = new Map((snap.buildings ?? []).map((b) => [b.id, b.kw]));
  const share = (id: string) => (load > 0 ? Math.min(1, Math.max(0, (byId.get(id) ?? 0) / load)) : 0);

  return {
    campus_load_kw: load,
    load_lag_1h: Math.max(0, lag1h),
    load_lag_24h: Math.max(0, mu24),
    load_lag_168h: Math.max(0, mu24),
    rolling_mean_24h: Math.max(0, mu24),
    rolling_std_24h: sd24,
    load_residual_24h: residual,
    load_zscore_24h: residual / sd24,
    hour_sin: Math.sin((2 * Math.PI * hour) / 24),
    hour_cos: Math.cos((2 * Math.PI * hour) / 24),
    dow_sin: Math.sin((2 * Math.PI * dow) / 7),
    is_break: 0,
    temperature_c: 22,
    gu_share: share("BLD-MAIN"),
    science_share: share("BLD-SCI"),
    engineering_share: share("BLD-ENG"),
  };
}

export function useAnomaly(snapshot: HorizonxSnapshot | null, pollMs = 10000): AnomalyState {
  const [state, setState] = useState<AnomalyState>(INITIAL);
  // Keep the latest snapshot in a ref so the interval always sees fresh data.
  const snapRef = useRef<HorizonxSnapshot | null>(snapshot);
  snapRef.current = snapshot;

  const check = useCallback(async () => {
    const snap = snapRef.current;
    if (!snap || !snap.campus_load_kw) return;

    // Highest-load building — the node we flag red when an anomaly fires.
    const top = [...(snap.buildings ?? [])].sort((a, b) => b.kw - a.kw)[0];

    try {
      const res = await fetch("/api/ml/anomaly", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ building_id: 0, features: buildFeatures(snap) }),
        signal: AbortSignal.timeout(5000),
      });
      if (!res.ok) {
        setState((p) => ({ ...p, available: false, lastUpdate: Date.now() }));
        return;
      }
      const result = (await res.json()) as AnomalyResult;
      setState({
        result,
        available: true,
        topBuildingId: result.is_anomaly ? (top ? `bld-${top.id}` : null) : null,
        lastUpdate: Date.now(),
      });
    } catch {
      setState((p) => ({ ...p, available: false, lastUpdate: Date.now() }));
    }
  }, []);

  useEffect(() => {
    void check();
    const id = window.setInterval(() => void check(), pollMs);
    return () => window.clearInterval(id);
  }, [check, pollMs]);

  return state;
}

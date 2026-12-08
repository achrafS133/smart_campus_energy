import { useCallback, useEffect, useState } from "react";

/**
 * Model-quality signals from the FastAPI serving layer.
 *
 * `GET /drift` → PSI (Population Stability Index) of recent inputs vs the
 * training baseline. Response shape mirrors `drift.py:DriftMonitor.summary()`:
 *   { enabled, max_psi, overall_status, features: { <feat>: {psi, status, n_samples} } }
 *
 * PSI thresholds (server-side): < 0.10 none · 0.10–0.25 moderate · > 0.25 significant.
 */
export type DriftStatus = "none" | "moderate" | "significant" | "insufficient_data";

export interface DriftFeature {
  psi: number;
  status: DriftStatus;
  n_samples: number;
}

export interface DriftSummary {
  enabled: boolean;
  max_psi: number;
  overall_status: DriftStatus;
  monitored_features: string[];
  features: Record<string, DriftFeature>;
}

export interface DriftState {
  drift: DriftSummary | null;
  available: boolean;
  lastUpdate: number | null;
}

const INITIAL: DriftState = { drift: null, available: false, lastUpdate: null };

export function useDrift(pollMs = 15000): DriftState {
  const [state, setState] = useState<DriftState>(INITIAL);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch("/api/ml/drift", { signal: AbortSignal.timeout(5000) });
      // 503 = drift monitor disabled (e.g. ASHRAE mode) — treat as "not available".
      if (!res.ok) {
        setState({ drift: null, available: false, lastUpdate: Date.now() });
        return;
      }
      const drift = (await res.json()) as DriftSummary;
      setState({ drift, available: true, lastUpdate: Date.now() });
    } catch {
      setState((prev) => ({ ...prev, available: false, lastUpdate: Date.now() }));
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => void refresh(), pollMs);
    return () => window.clearInterval(id);
  }, [refresh, pollMs]);

  return state;
}

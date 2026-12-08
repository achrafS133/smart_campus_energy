import { useCallback, useEffect, useState } from "react";

export interface MlMetricsSnapshot {
  predictionsTotal: number | null;
  anomaliesDetected: number | null;
  telemetryTicks: number | null;
  maxPsi: number | null;
  loaded: boolean;
}

const INITIAL: MlMetricsSnapshot = {
  predictionsTotal: null,
  anomaliesDetected: null,
  telemetryTicks: null,
  maxPsi: null,
  loaded: false,
};

/** Parse a Prometheus exposition line for a metric name (ignores label sets). */
function scrapeMetric(text: string, name: string): number | null {
  const re = new RegExp(`^${name}(?:\\{[^}]*\\})?\\s+([\\d.eE+-]+)`, "gm");
  let sum = 0;
  let found = false;
  for (const m of text.matchAll(re)) {
    sum += parseFloat(m[1]);
    found = true;
  }
  return found ? sum : null;
}

function scrapeMaxPsi(text: string): number | null {
  const re = /^feature_drift_psi\{[^}]*\}\s+([\d.eE+-]+)/gm;
  let max = 0;
  let found = false;
  for (const m of text.matchAll(re)) {
    max = Math.max(max, parseFloat(m[1]));
    found = true;
  }
  return found ? max : null;
}

/**
 * Live ML counters from FastAPI `/metrics` (proxied as `/api/ml/metrics`).
 * Works for local :8000 and Cloud Run prod.
 */
export function useMlMetrics(pollMs = 10_000): MlMetricsSnapshot {
  const [snap, setSnap] = useState<MlMetricsSnapshot>(INITIAL);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch("/api/ml/metrics", { signal: AbortSignal.timeout(8000) });
      if (!res.ok) {
        setSnap((prev) => ({ ...prev, loaded: false }));
        return;
      }
      const text = await res.text();
      const predictionsTotal =
        scrapeMetric(text, "app_predictions_total") ??
        scrapeMetric(text, "predictions_total");
      const anomaliesDetected =
        scrapeMetric(text, "app_anomalies_detected_total") ??
        scrapeMetric(text, "anomalies_detected_total");
      const telemetryTicks = scrapeMetric(text, "telemetry_ticks_total");
      const maxPsi = scrapeMaxPsi(text);

      setSnap({
        predictionsTotal,
        anomaliesDetected,
        telemetryTicks,
        maxPsi,
        loaded: predictionsTotal != null,
      });
    } catch {
      setSnap((prev) => ({ ...prev, loaded: false }));
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(refresh, pollMs);
    return () => window.clearInterval(id);
  }, [refresh, pollMs]);

  return snap;
}

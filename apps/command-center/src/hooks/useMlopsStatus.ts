import { useCallback, useEffect, useState } from "react";

export type MlopsState = "idle" | "running" | "success" | "failed";

export interface MlopsStatus {
  state: MlopsState;
  reason: string;
  source: string;
  message: string;
  started_at: string | null;
  finished_at: string | null;
  nodes: Record<string, string>;
  updated_at: string;
}

const EMPTY: MlopsStatus = {
  state: "idle",
  reason: "",
  source: "",
  message: "",
  started_at: null,
  finished_at: null,
  nodes: {},
  updated_at: "",
};

/**
 * Poll + SSE for MLOps retrain lifecycle (colors LightGBM / FastAPI / MLflow).
 */
export function useMlopsStatus() {
  const [status, setStatus] = useState<MlopsStatus>(EMPTY);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch("/api/ml/mlops/status");
      if (!res.ok) return;
      const data = (await res.json()) as MlopsStatus;
      setStatus(data);
    } catch {
      /* API may be down during local boot */
    }
  }, []);

  useEffect(() => {
    void refresh();
    const poll = window.setInterval(() => void refresh(), 8000);

    let es: EventSource | null = null;
    try {
      es = new EventSource("/api/ml/mlops/events");
      es.onmessage = (ev) => {
        try {
          setStatus(JSON.parse(ev.data) as MlopsStatus);
        } catch {
          /* ignore malformed */
        }
      };
    } catch {
      /* EventSource unsupported / proxy missing — poll only */
    }

    return () => {
      window.clearInterval(poll);
      es?.close();
    };
  }, [refresh]);

  return { status, refresh };
}

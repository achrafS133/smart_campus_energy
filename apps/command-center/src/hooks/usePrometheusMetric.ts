import { useCallback, useEffect, useState } from "react";

interface PromQueryResult {
  value: number | null;
  loading: boolean;
}

/**
 * Instant Prometheus query via Vite proxy → `:9090/api/v1/query`.
 * Use when the local stack scrapes FastAPI (local API mode only).
 */
export function usePrometheusMetric(query: string, pollMs = 12_000): PromQueryResult {
  const [value, setValue] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const url = `/api/prom/query?query=${encodeURIComponent(query)}`;
      const res = await fetch(url, { signal: AbortSignal.timeout(8000) });
      if (!res.ok) return;
      const body = (await res.json()) as {
        data?: { result?: Array<{ value?: [number, string] }> };
      };
      const raw = body.data?.result?.[0]?.value?.[1];
      setValue(raw != null ? parseFloat(raw) : null);
    } catch {
      setValue(null);
    } finally {
      setLoading(false);
    }
  }, [query]);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(refresh, pollMs);
    return () => window.clearInterval(id);
  }, [refresh, pollMs]);

  return { value, loading };
}

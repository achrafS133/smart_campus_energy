import { useEffect, useRef, useState } from "react";
import type { HorizonxSnapshot, HorizonxSseEvent } from "../types/horizonx";

/**
 * Real-time HorizonX energy stream.
 *
 * Primary transport = Server-Sent Events on `/api/horizonx/events`
 * (proxied by Vite to `mqtt_live_dashboard.py:8888/events`).
 * If SSE is unavailable (dashboard offline, proxy down) we degrade gracefully
 * to polling `/api/horizonx/state` so the Command Center never shows a dead UI.
 */
export interface HorizonxLive {
  snapshot: HorizonxSnapshot | null;
  connected: boolean;
  transport: "sse" | "poll" | "offline";
  lastUpdate: number | null;
}

const INITIAL: HorizonxLive = {
  snapshot: null,
  connected: false,
  transport: "offline",
  lastUpdate: null,
};

export function useHorizonxSSE(pollFallbackMs = 5000): HorizonxLive {
  const [live, setLive] = useState<HorizonxLive>(INITIAL);
  const esRef = useRef<EventSource | null>(null);
  const pollRef = useRef<number | null>(null);

  useEffect(() => {
    let cancelled = false;

    const applySnapshot = (data: HorizonxSnapshot, transport: "sse" | "poll") => {
      if (cancelled) return;
      setLive({ snapshot: data, connected: true, transport, lastUpdate: Date.now() });
    };

    // --- Fallback: poll /api/horizonx/state ---------------------------------
    const startPolling = () => {
      if (pollRef.current) return;
      const tick = async () => {
        try {
          const res = await fetch("/api/horizonx/state", { signal: AbortSignal.timeout(4000) });
          if (res.ok) {
            applySnapshot((await res.json()) as HorizonxSnapshot, "poll");
            return;
          }
        } catch {
          /* ignore — keep last snapshot, mark offline below */
        }
        if (!cancelled) setLive((prev) => ({ ...prev, connected: false, transport: "offline" }));
      };
      void tick();
      pollRef.current = window.setInterval(tick, pollFallbackMs);
    };

    // --- Primary: SSE stream -------------------------------------------------
    const startSse = () => {
      try {
        const es = new EventSource("/api/horizonx/events");
        esRef.current = es;

        es.onmessage = (evt) => {
          try {
            const parsed = JSON.parse(evt.data) as HorizonxSseEvent;
            if (parsed?.data) applySnapshot(parsed.data, "sse");
          } catch {
            /* ignore malformed frame */
          }
        };

        es.onerror = () => {
          // Browser will retry SSE automatically; meanwhile ensure polling covers us.
          es.close();
          esRef.current = null;
          startPolling();
        };
      } catch {
        startPolling();
      }
    };

    startSse();

    return () => {
      cancelled = true;
      esRef.current?.close();
      if (pollRef.current) window.clearInterval(pollRef.current);
    };
  }, [pollFallbackMs]);

  return live;
}

export type HealthStatus = "up" | "down" | "checking" | "unknown";

export interface HealthResult {
  status: HealthStatus;
  checkedAt: number;
  latencyMs?: number;
}

const cache = new Map<string, HealthResult>();

export function getCachedHealth(key: string): HealthResult {
  return cache.get(key) ?? { status: "unknown", checkedAt: 0 };
}

export function getHealthStatus(key: string): HealthStatus {
  return getCachedHealth(key).status;
}

async function probeUrl(path: string): Promise<HealthResult> {
  const started = performance.now();
  try {
    const response = await fetch(path, {
      method: "GET",
      signal: AbortSignal.timeout(4500),
    });
    const latencyMs = Math.round(performance.now() - started);
    const status: HealthStatus = response.ok ? "up" : "down";
    const result: HealthResult = { status, checkedAt: Date.now(), latencyMs };
    cache.set(path, result);
    return result;
  } catch {
    const result: HealthResult = {
      status: "down",
      checkedAt: Date.now(),
      latencyMs: Math.round(performance.now() - started),
    };
    cache.set(path, result);
    return result;
  }
}

export async function checkHealth(path: string): Promise<HealthResult> {
  cache.set(path, { status: "checking", checkedAt: Date.now() });
  return probeUrl(path);
}

/** Try primary chatbot health, then fallback ports via Vite proxy. */
export async function checkChatbotHealth(
  primary = "/health/brain",
  fallbacks: string[] = ["/health/brain-alt"],
): Promise<HealthResult> {
  cache.set(primary, { status: "checking", checkedAt: Date.now() });
  const primaryResult = await probeUrl(primary);
  if (primaryResult.status === "up") return primaryResult;

  for (const fallback of fallbacks) {
    cache.set(fallback, { status: "checking", checkedAt: Date.now() });
    const result = await probeUrl(fallback);
    if (result.status === "up") {
      cache.set(primary, result);
      return result;
    }
  }

  cache.set(primary, { status: "down", checkedAt: Date.now() });
  return { status: "down", checkedAt: Date.now() };
}

export async function pollHealthChecks(
  paths: string[],
  onUpdate: (path: string, result: HealthResult) => void,
  options?: { includeChatbotFallback?: boolean },
): Promise<() => void> {
  const unique = [...new Set(paths.filter(Boolean))];

  const run = async () => {
    await Promise.all(
      unique.map(async (path) => {
        if (path === "/health/brain" && options?.includeChatbotFallback) {
          const result = await checkChatbotHealth(path);
          onUpdate(path, result);
          return;
        }
        const result = await checkHealth(path);
        onUpdate(path, result);
      }),
    );
  };

  await run();
  const interval = window.setInterval(run, 30_000);
  return () => window.clearInterval(interval);
}

export function statusColor(status: HealthStatus): string {
  switch (status) {
    case "up":
      return "text-emerald-400";
    case "down":
      return "text-red-400";
    case "checking":
      return "text-amber-400";
    default:
      return "text-slate-400";
  }
}

export function statusBg(status: HealthStatus): string {
  switch (status) {
    case "up":
      return "bg-emerald-500/15 border-emerald-500/30 text-emerald-300";
    case "down":
      return "bg-red-500/15 border-red-500/30 text-red-300";
    case "checking":
      return "bg-amber-500/15 border-amber-500/30 text-amber-300";
    default:
      return "bg-slate-500/15 border-slate-500/30 text-slate-400";
  }
}

export function statusLabel(status: HealthStatus): string {
  switch (status) {
    case "up":
      return "En ligne";
    case "down":
      return "Hors ligne";
    case "checking":
      return "Vérification…";
    default:
      return "Inconnu";
  }
}

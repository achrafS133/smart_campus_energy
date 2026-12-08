import { AmbientBackground } from "../components/AmbientBackground";
import { SiteFooter } from "../components/SiteFooter";
import { SupportWidget } from "../components/SupportWidget";
import { TopBar } from "../components/TopBar";
import { PortalProvider } from "../context/PortalContext";
import type { PortalContextValue } from "../context/PortalContext";
import {
  getHealthProxyPaths,
  getStoredProfile,
  setStoredProfile,
  type StackProfile,
  type ToolDefinition,
  toolRegistry,
} from "../config/toolRegistry";
import {
  type HealthResult,
  type HealthStatus,
  pollHealthChecks,
} from "../services/healthCheck";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Outlet } from "react-router-dom";

export function AppShell() {
  const [profile, setProfileState] = useState<StackProfile>(getStoredProfile);
  const [healthMap, setHealthMap] = useState<Record<string, HealthResult>>({});
  const [toast, setToast] = useState<string | null>(null);

  const setProfile = useCallback((next: StackProfile) => {
    setProfileState(next);
    setStoredProfile(next);
  }, []);

  const proxyPaths = useMemo(() => getHealthProxyPaths(profile), [profile]);

  useEffect(() => {
    let cancelled = false;
    let stop: (() => void) | undefined;

    pollHealthChecks(
      proxyPaths,
      (path, result) => {
        if (!cancelled) setHealthMap((prev) => ({ ...prev, [path]: result }));
      },
      { includeChatbotFallback: true },
    ).then((cleanup) => {
      stop = cleanup;
    });

    return () => {
      cancelled = true;
      stop?.();
    };
  }, [proxyPaths]);

  const openChatbot = useCallback(() => {
    const status = healthMap["/health/brain"]?.status ?? "unknown";
    if (status === "down") {
      setToast(
        "pfe_brain n'est pas démarré. Lancez .\\scripts\\start.ps1 dans pfe_brain\\",
      );
      window.setTimeout(() => setToast(null), 7000);
      return;
    }
    window.open(toolRegistry.chatbotUrl, "_blank", "noopener,noreferrer");
  }, [healthMap]);

  const getHealth = useCallback(
    (tool: ToolDefinition): HealthStatus => {
      if (!tool.healthProxy) return "unknown";
      return healthMap[tool.healthProxy]?.status ?? "unknown";
    },
    [healthMap],
  );

  const getLatency = useCallback(
    (tool: ToolDefinition): number | undefined => {
      if (!tool.healthProxy) return undefined;
      return healthMap[tool.healthProxy]?.latencyMs;
    },
    [healthMap],
  );

  const value: PortalContextValue = {
    profile,
    setProfile,
    healthMap,
    openChatbot,
    getHealth,
    getLatency,
  };

  return (
    <PortalProvider value={value}>
      <AmbientBackground />
      <div className="relative flex min-h-screen flex-col">
        <TopBar onOpenChatbot={openChatbot} />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
          <Outlet context={value} />
        </main>
        <SiteFooter />
        <SupportWidget />
        {toast ? (
          <div className="fixed bottom-28 right-6 z-50 max-w-sm animate-fade-up rounded-2xl border border-gold/30 bg-navy-panel/90 px-5 py-4 text-sm text-white shadow-glow backdrop-blur-xl">
            {toast}
          </div>
        ) : null}
      </div>
    </PortalProvider>
  );
}

export { usePortal } from "../context/PortalContext";

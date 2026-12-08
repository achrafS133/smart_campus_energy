import {
  createContext,
  useContext,
  type ReactNode,
} from "react";
import type { StackProfile, ToolDefinition } from "../config/toolRegistry";
import type { HealthResult, HealthStatus } from "../services/healthCheck";

export interface PortalContextValue {
  profile: StackProfile;
  setProfile: (profile: StackProfile) => void;
  healthMap: Record<string, HealthResult>;
  openChatbot: () => void;
  getHealth: (tool: ToolDefinition) => HealthStatus;
  getLatency: (tool: ToolDefinition) => number | undefined;
}

export const PortalContext = createContext<PortalContextValue | null>(null);

export function usePortal(): PortalContextValue {
  const ctx = useContext(PortalContext);
  if (!ctx) {
    throw new Error("usePortal must be used within AppShell");
  }
  return ctx;
}

interface PortalProviderProps {
  value: PortalContextValue;
  children: ReactNode;
}

export function PortalProvider({ value, children }: PortalProviderProps) {
  return (
    <PortalContext.Provider value={value}>{children}</PortalContext.Provider>
  );
}

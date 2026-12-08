import registry from "./tools.registry.json";

export type StackProfile = "batch" | "iot" | "full";

export type ToolCategory =
  | "hero"
  | "monitoring"
  | "ml-apis"
  | "iot-stream"
  | "docs";

export interface ToolDefinition {
  id: string;
  name: string;
  subtitle?: string;
  description: string;
  url: string;
  port: number | null;
  category: ToolCategory;
  profiles: StackProfile[];
  healthProxy?: string;
  icon?: string;
  featured?: boolean;
}

export interface SoutenanceStep {
  id: string;
  toolId?: string;
  title: string;
  description: string;
}

export interface PortConflict {
  port: number;
  services: string[];
}

export interface ToolRegistry {
  profiles: StackProfile[];
  defaultProfile: StackProfile;
  chatbotUrl: string;
  chatbotFallbackPorts: number[];
  tools: ToolDefinition[];
  soutenanceSteps: SoutenanceStep[];
  portConflicts: PortConflict[];
}

export const toolRegistry = registry as ToolRegistry;

export const PROFILE_STORAGE_KEY = "cea-stack-profile";

export const PROFILE_LABELS: Record<StackProfile, string> = {
  batch: "ML Platform",
  iot: "IoT Edge",
  full: "Full stack",
};

export function getStoredProfile(): StackProfile {
  try {
    const stored = localStorage.getItem(PROFILE_STORAGE_KEY);
    if (stored === "batch" || stored === "iot" || stored === "full") return stored;
  } catch {
    /* localStorage unavailable */
  }
  return toolRegistry.defaultProfile;
}

export function setStoredProfile(profile: StackProfile): void {
  try {
    localStorage.setItem(PROFILE_STORAGE_KEY, profile);
  } catch {
    /* ignore */
  }
}

export function getToolsForProfile(profile: StackProfile): ToolDefinition[] {
  if (profile === "full") {
    const seen = new Set<string>();
    return toolRegistry.tools.filter((tool) => {
      if (seen.has(tool.id)) return false;
      seen.add(tool.id);
      return tool.profiles.includes("batch") || tool.profiles.includes("iot") || tool.profiles.includes("full");
    });
  }
  return toolRegistry.tools.filter((tool) => tool.profiles.includes(profile));
}

export function getToolsByCategory(
  profile: StackProfile,
  category: ToolCategory,
): ToolDefinition[] {
  return getToolsForProfile(profile).filter((tool) => tool.category === category);
}

export function getChatbotTool(): ToolDefinition {
  return (
    toolRegistry.tools.find((tool) => tool.id === "chatbot") ??
    toolRegistry.tools[0]
  );
}

export function getSoutenanceSteps(profile: StackProfile): SoutenanceStep[] {
  const toolsById = new Map(
    getToolsForProfile(profile).map((tool) => [tool.id, tool]),
  );

  return toolRegistry.soutenanceSteps.filter((step) => {
    if (!step.toolId) return true;
    return toolsById.has(step.toolId);
  });
}

export function resolveSoutenanceTool(
  step: SoutenanceStep,
  profile: StackProfile,
): ToolDefinition | null {
  if (!step.toolId) return null;
  return getToolsForProfile(profile).find((t) => t.id === step.toolId) ?? null;
}

export function getHealthProxyPaths(profile: StackProfile): string[] {
  const paths = getToolsForProfile(profile)
    .map((tool) => tool.healthProxy)
    .filter((path): path is string => Boolean(path));
  return [...new Set(paths)];
}

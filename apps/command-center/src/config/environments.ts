export type EnvironmentId = "localhost" | "staging" | "cloud";

export interface EnvironmentConfig {
  id: EnvironmentId;
  label: string;
  chatbotBaseUrl: string;
  chatbotFallbackPorts: number[];
}

export const environments: Record<EnvironmentId, EnvironmentConfig> = {
  localhost: {
    id: "localhost",
    label: "Localhost",
    chatbotBaseUrl: "http://localhost:8091/",
    chatbotFallbackPorts: [8094, 8092, 8093],
  },
  staging: {
    id: "staging",
    label: "Staging",
    chatbotBaseUrl: "https://staging.campus-hub.local/advisor/",
    chatbotFallbackPorts: [],
  },
  cloud: {
    id: "cloud",
    label: "Cloud",
    chatbotBaseUrl: "https://campus-hub.local/advisor/",
    chatbotFallbackPorts: [],
  },
};

export const ACTIVE_ENV: EnvironmentId = "localhost";

export function getActiveEnvironment(): EnvironmentConfig {
  return environments[ACTIVE_ENV];
}

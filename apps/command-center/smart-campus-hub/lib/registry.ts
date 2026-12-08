import registry from "@/config/tools.registry.json"

export type ProfileId = "batch" | "iot" | "full"
export type Category = "monitoring" | "ml-apis" | "iot-stream" | "docs"
export type HealthStatus = "online" | "degraded" | "offline" | "unknown"

export interface Tool {
  id: string
  name: string
  description: string
  url: string
  port: number
  category: Category
  profiles: ProfileId[]
  healthProxy?: string
  icon: string
}

export interface Profile {
  id: ProfileId
  name: string
  label: string
  description: string
  accent: "gold" | "cyan" | "blue"
}

export interface Chatbot {
  id: string
  name: string
  tagline: string
  description: string
  url: string
  port: number
  tags: string[]
  healthProxy?: string
  icon: string
}

export interface RegistryMeta {
  project: string
  institution: string
  student: string
  year: string
  chatbotUrl: string
}

export const meta = registry.meta as RegistryMeta
export const profiles = registry.profiles as Profile[]
export const chatbot = registry.chatbot as Chatbot
export const tools = [...registry.tools, ...registry.docs] as Tool[]

export const categories: {
  id: Category
  label: string
  description: string
}[] = [
  { id: "monitoring", label: "Monitoring", description: "Observabilité, métriques et tableaux de bord" },
  { id: "ml-apis", label: "ML & APIs", description: "Modèles, inférence et passerelles applicatives" },
  { id: "iot-stream", label: "IoT & Streaming", description: "Capteurs, brokers et traitement temps réel" },
  { id: "docs", label: "Docs", description: "Documentation et architecture" },
]

export function getToolsByProfile(profile: ProfileId): Tool[] {
  return tools.filter((t) => t.profiles.includes(profile))
}

export function getToolsByCategory(category: Category, profile?: ProfileId): Tool[] {
  return tools.filter((t) => t.category === category && (!profile || t.profiles.includes(profile)))
}

export function categoryLabel(category: Category): string {
  return categories.find((c) => c.id === category)?.label ?? category
}

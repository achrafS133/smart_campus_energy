import type { Category } from "@/lib/registry"

export interface EditorialSectionConfig {
  key: Category | "mission"
  eyebrow: string
  title: string
  headline: string
  description: string
  stackPoints: string[]
  imageUrl: string
  imageAlt: string
  gradient: "bottom" | "left" | "right"
}

/** Bundled under /public/images/editorial — avoids broken external Unsplash links */
const IMG = {
  hero: "/images/editorial/hero.jpg",
  mission: "/images/editorial/mission.jpg",
  chatbot: "/images/editorial/chatbot.jpg",
  iot: "/images/editorial/iot.jpg",
  ml: "/images/editorial/ml.jpg",
  monitoring: "/images/editorial/monitoring.jpg",
  docs: "/images/editorial/docs-ev.jpg",
} as const

export const MISSION_SECTION: EditorialSectionConfig = {
  key: "mission",
  eyebrow: "Objectif PFE",
  title: "Smart Campus Energy",
  headline: "ANALYSE & OPTIMISATION ÉNERGÉTIQUE",
  description:
    "Modéliser, superviser et réduire la consommation du campus UMI / UM6P — capteurs IoT, pipelines temps réel, modèles ML et conseiller IA unifiés dans un hub opérationnel.",
  stackPoints: [
    "Ingestion IoT & streaming Kafka",
    "Prédiction charge & anomalies ML",
    "Dashboards Grafana & alerting",
    "Advisor Graph-RAG multi-agent",
  ],
  imageUrl: IMG.mission,
  imageAlt: "Tableau de bord d'analyse énergétique et métriques temps réel",
  gradient: "left",
}

export const CATEGORY_EDITORIAL: Record<
  Category,
  Omit<EditorialSectionConfig, "key">
> = {
  monitoring: {
    eyebrow: "Observabilité",
    title: "Monitoring & Métriques",
    headline: "SUPERVISION OPÉRATIONNELLE",
    description:
      "Visualisation temps réel, alerting et traçabilité des services — une vue exécutive sur la santé de l'écosystème campus.",
    stackPoints: ["Grafana dashboards", "Prometheus metrics", "Health probes", "SLA alerting"],
    imageUrl: IMG.monitoring,
    imageAlt: "Infrastructure cloud et réseau de supervision nocturne",
    gradient: "right",
  },
  "ml-apis": {
    eyebrow: "Intelligence",
    title: "ML & APIs",
    headline: "MODÈLES & ENDPOINTS REST",
    description:
      "Registry MLflow, entraînement batch et APIs de prédiction pour la charge électrique, la détection d'anomalies et la recommandation d'actions.",
    stackPoints: ["MLflow registry", "FastAPI services", "Feature store", "Batch scoring"],
    imageUrl: IMG.ml,
    imageAlt: "Baies serveurs et infrastructure ML en environnement industriel",
    gradient: "left",
  },
  "iot-stream": {
    eyebrow: "Infrastructure",
    title: "IoT & Streaming",
    headline: "CAPTEURS & PIPELINE TEMPS RÉEL",
    description:
      "Flux de données campus — smart meters, capteurs environnementaux et bus événementiel pour alimenter l'analyse énergétique en continu.",
    stackPoints: ["Kafka · Redpanda", "Spark Streaming", "TimescaleDB", "Edge gateways"],
    imageUrl: IMG.iot,
    imageAlt: "Campus universitaire moderne avec infrastructure connectée",
    gradient: "right",
  },
  docs: {
    eyebrow: "Documentation",
    title: "Architecture & Ressources",
    headline: "BLUEPRINT & LIVRABLES PFE",
    description:
      "Schémas d'architecture, guides de déploiement et documentation technique — le socle du projet Smart Campus Energy.",
    stackPoints: ["Architecture C4", "Runbooks", "API reference", "Hub opérationnel"],
    imageUrl: IMG.docs,
    imageAlt: "Station de recharge électrique sur campus — véhicule en charge de nuit",
    gradient: "left",
  },
}

export const HERO_IMAGE = {
  url: IMG.hero,
  alt: "Skyline urbain et campus intelligent de nuit",
}

export const CHATBOT_IMAGE = {
  url: IMG.chatbot,
  alt: "Panneaux solaires et réseau énergétique intelligent",
}

export const SECTION_ORDER: Category[] = ["iot-stream", "ml-apis", "monitoring", "docs"]

/** Hero & accroches — objectif PFE (remplace le mode jury) */
export const PROJECT_OBJECTIVE = {
  label: "Objectif du projet",
  summary:
    "Modéliser, superviser et réduire la consommation énergétique du campus UMI / UM6P — capteurs IoT, pipelines temps réel, modèles ML et conseiller IA dans un hub unifié.",
  anchor: "#objectif",
} as const


/**
 * Static objectives & pipeline activity labels for Command Center.
 * All labels use business terminology — no repo/folder names.
 */
export type ProjectStatus = "actif" | "ralenti" | "en_mouvement";

export interface ObjectiveItem {
  id: string;
  label: string;
  done?: boolean;
  hidden?: boolean;
}

export interface CampusProject {
  id: string;
  name: string;
  status: ProjectStatus;
  hidden?: boolean;
}

export const MACRO_OBJECTIVES: ObjectiveItem[] = [
  { id: "m1", label: "WAPE campus < 3 % (LightGBM 2,07 %)", done: true },
  { id: "m2", label: "End-to-end MLOps pipeline (Kafka → MLflow → API)", done: true },
  { id: "m3", label: "Digital twin — 22 UM6P rooms", done: true },
  { id: "m4", label: "Production HTTPS deployment", done: true },
];

export const MESO_OBJECTIVES: ObjectiveItem[] = [
  { id: "s1", label: "Drift PSI monitoring", done: true },
  { id: "s2", label: "Live MQTT dashboard", done: true },
  { id: "s3", label: "Energy advisor chatbot", done: true },
  { id: "s4", label: "Grafana forecast + anomaly panels", done: true },
];

export const MICRO_OBJECTIVES: ObjectiveItem[] = [
  { id: "u1", label: "Demo rehearsal 5–8 min", done: false },
  { id: "u2", label: "Final presentation", done: false },
  { id: "u3", label: "Drift monitoring MR", done: false },
  { id: "u4", label: "Executive Command Center UI", done: true },
];

export const CAMPUS_PROJECTS: CampusProject[] = [
  { id: "ml-platform", name: "ML Platform", status: "actif" },
  { id: "iot-edge", name: "IoT Edge", status: "en_mouvement" },
  { id: "advisor", name: "Energy Advisor", status: "actif" },
  { id: "portal", name: "Campus Portal", status: "en_mouvement" },
  { id: "cloud", name: "Cloud Production", status: "actif" },
];

export const MATURITY_SCORES = [
  { label: "ML & Forecast", value: 92 },
  { label: "MLOps", value: 85 },
  { label: "IoT Edge", value: 78 },
  { label: "Deliverables", value: 65 },
];

/** Pipeline activity strip — business labels only. */
export const PIPELINE_ACTIVITY = [
  { id: "sensors", label: "IoT Sensors", intensity: 0.85 },
  { id: "kafka", label: "Kafka", intensity: 0.6 },
  { id: "forecast", label: "ML Forecast", intensity: 0.7 },
  { id: "api", label: "Inference API", intensity: 0.7 },
  { id: "registry", label: "Model Registry", intensity: 0.55 },
  { id: "monitoring", label: "Monitoring", intensity: 0.5 },
  { id: "advisor", label: "Energy Advisor", intensity: 0.65 },
];

/** @deprecated use PIPELINE_ACTIVITY */
export const DOMAIN_ACTIVITY = PIPELINE_ACTIVITY;

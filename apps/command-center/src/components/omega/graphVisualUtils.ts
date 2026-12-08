import { STATUS_COLOR, type CampusNode, type GraphLayer } from "../../data/campusGraph";

const ACCENT: Record<string, string> = {
  cyan: "#22d3ee",
  gold: "#c9a227",
  violet: "#a78bfa",
  emerald: "#34d399",
};

/** Layer depth for the 3D preset layout (fixed positions → no jitter). */
export const LAYER_Z: Record<GraphLayer, number> = {
  root: 42,
  stack: 32,
  pipeline: 22,
  medallion: 12,
  model: 2,
  serving: -8,
  edge: -8,
  building: -22,
  sensor: -28,
};

export function nodeColor(node: CampusNode): string {
  if (node.status && node.status !== "idle") return STATUS_COLOR[node.status];
  return node.accent ? ACCENT[node.accent] : STATUS_COLOR.idle;
}

/** Active, gold-accent, or warning/anomaly nodes get a neon halo. */
export function shouldNeonGlow(node: CampusNode): boolean {
  return (
    node.status === "active" ||
    node.status === "warning" ||
    node.status === "anomaly" ||
    node.accent === "gold"
  );
}

export function glowIntensity(node: CampusNode): number {
  if (node.status === "anomaly") return 1;
  if (node.status === "warning") return 0.85;
  if (node.accent === "gold") return 0.75;
  if (node.status === "active") return 0.65;
  return 0;
}

/** Map graph coords (0–100) to Cytoscape preset pixels. */
export function toCyCoords(x: number, y: number): { x: number; y: number } {
  return { x: x * 9, y: y * 7 };
}

/** Map graph coords to fixed 3D positions. */
export function to3DCoords(node: CampusNode): { x: number; y: number; z: number } {
  return {
    x: (node.x - 50) * 8,
    y: -(node.y - 50) * 8,
    z: LAYER_Z[node.layer],
  };
}

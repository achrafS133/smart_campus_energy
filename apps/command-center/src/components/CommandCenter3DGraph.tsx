/**
 * OMEGA OS V4 — Sci-Fi 3D pipeline graph with SSE-driven node status.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ForceGraph3D, { type ForceGraphMethods } from "react-force-graph-3d";
import * as THREE from "three";
import {
  STATUS_COLOR,
  type CampusEdge,
  type CampusNode,
  type NodeStatus,
} from "../data/campusGraph";
import type { DriftSummary } from "../hooks/useDrift";
import type { MlopsStatus } from "../hooks/useMlopsStatus";
import { CytoscapeGraph } from "./omega/CytoscapeGraph";
import { Graph3DErrorBoundary } from "./omega/Graph3DErrorBoundary";
import { setupGraphBloom, type GraphBloomHandle } from "./omega/graphBloomSetup";
import {
  animateGraphNodes,
  buildNodeGroup,
  createGlowLink,
  type Graph3DNode,
} from "./omega/graphNodeFactory";
import { glowIntensity, nodeColor, shouldNeonGlow, to3DCoords } from "./omega/graphVisualUtils";

export type GraphDisplayMode = "2d" | "3d";

export interface CommandCenter3DGraphProps {
  nodes: CampusNode[];
  edges: CampusEdge[];
  drift?: DriftSummary | null;
  mlops?: MlopsStatus | null;
  selectedId?: string | null;
  onSelect?: (node: CampusNode | null) => void;
  defaultMode?: GraphDisplayMode;
  embedded?: boolean;
  /** 0–1 live SSE activity — drives particle speed on edges. */
  liveIntensity?: number;
}

interface Graph3DLink {
  source: string;
  target: string;
  live?: boolean;
}

const STATUS_LABEL: Record<NodeStatus, string> = {
  idle: "Idle",
  active: "Active",
  warning: "Warning",
  anomaly: "Anomaly",
  offline: "Offline",
};

const CYAN_TRAIL = "#22d3ee";
const LIVE_TRAIL = "#6ee7b7";

function applyDriftOverlay(nodes: CampusNode[], drift: DriftSummary | null | undefined): CampusNode[] {
  if (!drift?.enabled) return nodes;
  return nodes.map((n) => {
    if (n.id !== "lgbm" && n.id !== "fastapi" && n.id !== "mlflow") return n;
    if (drift.overall_status === "significant") return { ...n, status: "anomaly" as NodeStatus };
    if (drift.overall_status === "moderate") return { ...n, status: "warning" as NodeStatus };
    return n;
  });
}

function applyMlopsOverlay(
  nodes: CampusNode[],
  mlops: MlopsStatus | null | undefined,
): CampusNode[] {
  if (!mlops || mlops.state === "idle") return nodes;
  return nodes.map((n) => {
    const hint = mlops.nodes?.[n.id];
    if (
      hint === "active" ||
      hint === "warning" ||
      hint === "anomaly" ||
      hint === "offline" ||
      hint === "idle"
    ) {
      return { ...n, status: hint };
    }
    return n;
  });
}

export function CommandCenter3DGraph({
  nodes,
  edges,
  drift = null,
  mlops = null,
  selectedId = null,
  onSelect,
  defaultMode = "3d",
  embedded = false,
  liveIntensity = 0.35,
}: CommandCenter3DGraphProps) {
  const [mode, setMode] = useState<GraphDisplayMode>(embedded ? "3d" : defaultMode);
  const [selected, setSelected] = useState<CampusNode | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const fgRef = useRef<ForceGraphMethods | undefined>(undefined);
  const bloomRef = useRef<GraphBloomHandle | undefined>(undefined);
  const liveRef = useRef(liveIntensity);
  const [dims, setDims] = useState({ w: 600, h: 460 });
  const [ready, setReady] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);
  const [graphFailed, setGraphFailed] = useState(false);

  liveRef.current = liveIntensity;

  const paintedNodes = useMemo(
    () => applyMlopsOverlay(applyDriftOverlay(nodes, drift), mlops),
    [nodes, drift, mlops],
  );

  const selectedNode = useMemo(
    () => paintedNodes.find((n) => n.id === selectedId) ?? selected,
    [paintedNodes, selectedId, selected],
  );

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const rect = entries[0]?.contentRect;
      if (rect && rect.width > 0 && rect.height > 0) {
        setDims({ w: Math.round(rect.width), h: Math.round(rect.height) });
      }
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    setReady(false);
    const t = window.setTimeout(() => setReady(true), 50);
    return () => window.clearTimeout(t);
  }, [dims.w, dims.h, paintedNodes.length, mode]);

  useEffect(() => {
    if (!ready || !autoRotate || mode !== "3d") return;
    let raf = 0;
    let angle = 0;
    const tick = (now: number) => {
      angle += 0.0016;
      const zoom = 255 + Math.sin(now * 0.00035) * 35;
      const yLift = 48 + Math.sin(now * 0.00055) * 12;
      fgRef.current?.cameraPosition(
        { x: Math.sin(angle) * zoom, y: yLift, z: Math.cos(angle) * zoom },
        { x: 0, y: 0, z: 0 },
        0,
      );
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ready, autoRotate, mode, paintedNodes.length]);

  useEffect(() => {
    if (!ready || mode !== "3d") return undefined;
    let cleanup: (() => void) | undefined;
    const inner = window.setTimeout(() => {
      bloomRef.current = setupGraphBloom(fgRef.current, dims.w, dims.h);
      cleanup = () => bloomRef.current?.cleanup();
    }, 120);
    return () => {
      window.clearTimeout(inner);
      cleanup?.();
      bloomRef.current = undefined;
    };
  }, [ready, mode, dims.w, dims.h]);

  useEffect(() => {
    bloomRef.current?.resize(dims.w, dims.h);
  }, [dims.w, dims.h]);

  useEffect(() => {
    if (!ready || mode !== "3d") return;
    let raf = 0;
    const loop = () => {
      const now = performance.now();
      const scene = fgRef.current?.scene() as THREE.Scene | undefined;
      if (scene) animateGraphNodes(scene, now);
      bloomRef.current?.tick(now);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [ready, mode]);

  const graphData = useMemo(
    () => ({
      nodes: paintedNodes.map<Graph3DNode>((n) => {
        const pos = to3DCoords(n);
        return {
          ...n,
          name: n.label,
          val: n.layer === "root" ? 8 : n.layer === "building" ? 5 : 4,
          color: nodeColor(n),
          glow: shouldNeonGlow(n),
          intensity: glowIntensity(n),
          fx: pos.x,
          fy: pos.y,
          fz: pos.z,
        };
      }),
      links: edges.map((e) => ({ source: e.from, target: e.to, live: e.live })),
    }),
    [paintedNodes, edges],
  );

  const focusNode = useCallback(
    (node: Graph3DNode) => {
      setAutoRotate(false);
      setSelected(node);
      onSelect?.(node);
      const dist = 90;
      const x = node.fx ?? 0;
      const y = node.fy ?? 0;
      const z = node.fz ?? 0;
      fgRef.current?.cameraPosition(
        { x: x + dist * 0.35, y: y + dist * 0.25, z: z + dist },
        { x, y, z },
        900,
      );
    },
    [onSelect],
  );

  const handleSelect = useCallback(
    (node: CampusNode | null) => {
      setSelected(node);
      onSelect?.(node);
    },
    [onSelect],
  );

  const graphKey = paintedNodes.map((n) => `${n.id}:${n.status ?? ""}`).join("|");
  const sseBadge =
    mlops?.state === "running"
      ? "RETRAIN"
      : drift?.overall_status === "significant"
        ? "DRIFT"
        : mlops?.state === "success"
          ? "NOMINAL"
          : "LIVE";

  const particleSpeed = useCallback(
    (l: object) => {
      const live = Boolean((l as Graph3DLink).live);
      const base = live ? 0.014 : 0.003;
      return base + liveRef.current * (live ? 0.012 : 0.002);
    },
    [],
  );

  const show2d = mode === "2d" || graphFailed;
  const show3d = !show2d && (embedded || mode === "3d");

  const cytoscapeFallback = (
    <CytoscapeGraph
      nodes={paintedNodes}
      edges={edges}
      selectedId={selectedNode?.id}
      onSelect={handleSelect}
    />
  );

  return (
    <div
      className={
        embedded
          ? "relative h-full w-full"
          : "relative flex h-full min-h-[420px] w-full flex-col bg-transparent"
      }
    >
      {!embedded && (
        <div className="hud-panel flex items-center justify-between px-3 py-2 font-hud text-[10px] uppercase tracking-[0.2em] text-slate-400">
          <span className="text-cyan-400/80">OMEGA pipeline · {sseBadge}</span>
          <div className="flex items-center gap-2">
            <span
              className={
                mlops?.state === "running" || drift?.overall_status === "significant"
                  ? "hud-led-error text-[10px]"
                  : "text-emerald-400"
              }
            >
              SSE
            </span>
            <div className="flex overflow-hidden rounded border border-cyan-400/25">
              {(["2d", "3d"] as GraphDisplayMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className={`px-2 py-0.5 uppercase ${
                    mode === m ? "bg-cyan-500/25 text-cyan-200 shadow-[0_0_12px_rgba(34,211,238,0.3)]" : "text-slate-500 hover:text-cyan-300"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <div ref={wrapRef} className="relative min-h-0 flex-1 overflow-hidden bg-[#000008]/40">
        {graphFailed && (
          <div className="pointer-events-none absolute left-2 top-2 z-20 rounded border border-amber-400/40 bg-amber-950/50 px-2 py-1 font-hud text-[9px] text-amber-200">
            3D indisponible — affichage 2D
          </div>
        )}

        {show2d && cytoscapeFallback}

        {show3d && !ready && (
          <div className="flex h-full min-h-[320px] items-center justify-center font-hud text-[10px] uppercase tracking-[0.2em] text-cyan-500/70">
            Initialisation du graphe 3D…
          </div>
        )}

        {show3d && ready && (
          <Graph3DErrorBoundary
            onError={() => setGraphFailed(true)}
            fallback={cytoscapeFallback}
          >
            <>
              <div className="pointer-events-auto absolute left-2 top-2 z-10 flex gap-1 font-hud text-[9px]">
                <button
                  type="button"
                  onClick={() => setAutoRotate((v) => !v)}
                  className={`hud-btn-scifi py-0.5 ${
                    autoRotate ? "hud-panel-active text-emerald-300" : "text-slate-400"
                  }`}
                >
                  {autoRotate ? "orbit ON" : "orbit OFF"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setAutoRotate(false);
                    fgRef.current?.cameraPosition({ x: 0, y: 48, z: 280 }, { x: 0, y: 0, z: 0 }, 700);
                  }}
                  className="hud-btn-scifi py-0.5 text-slate-400 hover:text-cyan-200"
                >
                  reset cam
                </button>
              </div>
              <ForceGraph3D
                key={graphKey}
                ref={fgRef}
                width={dims.w}
                height={dims.h}
                graphData={graphData}
                backgroundColor="rgba(0,0,0,0)"
                showNavInfo={false}
                enableNodeDrag={false}
                enableNavigationControls
                warmupTicks={60}
                cooldownTicks={0}
                nodeLabel="name"
                nodeColor={(n: object) => (n as Graph3DNode).color}
                nodeVal={(n: object) => (n as Graph3DNode).val}
                nodeOpacity={0.95}
                nodeThreeObject={(n: object) => buildNodeGroup(n as Graph3DNode)}
                nodeThreeObjectExtend={false}
                linkThreeObject={(l: object) => createGlowLink(Boolean((l as Graph3DLink).live))}
                linkThreeObjectExtend={true}
                linkPositionUpdate={(obj, { start, end }) => {
                  const mesh = obj as THREE.Mesh;
                  const mid = new THREE.Vector3().addVectors(start, end).multiplyScalar(0.5);
                  const dir = new THREE.Vector3().subVectors(end, start);
                  const len = dir.length();
                  mesh.position.copy(mid);
                  mesh.scale.set(1, len, 1);
                  mesh.quaternion.setFromUnitVectors(
                    new THREE.Vector3(0, 1, 0),
                    dir.clone().normalize(),
                  );
                }}
                linkColor={() => "rgba(0,0,0,0)"}
                linkWidth={0}
                linkOpacity={0}
                linkDirectionalParticles={(l: object) => ((l as Graph3DLink).live ? 16 : 4)}
                linkDirectionalParticleWidth={(l: object) => ((l as Graph3DLink).live ? 3.8 : 1.4)}
                linkDirectionalParticleSpeed={particleSpeed}
                linkDirectionalParticleColor={(l: object) =>
                  (l as Graph3DLink).live ? LIVE_TRAIL : CYAN_TRAIL
                }
                onNodeClick={(n: object) => focusNode(n as Graph3DNode)}
              />
            </>
          </Graph3DErrorBoundary>
        )}

        {!embedded && (
          <div className="hud-panel pointer-events-none absolute right-2 top-2 flex flex-col gap-1 p-1.5 font-hud text-[8px] text-slate-400">
            {(["active", "warning", "anomaly", "offline"] as NodeStatus[]).map((s) => (
              <span key={s} className="flex items-center gap-1">
                <span
                  className="inline-block h-1.5 w-1.5 rounded-full shadow-[0_0_6px_currentColor]"
                  style={{ background: STATUS_COLOR[s], color: STATUS_COLOR[s] }}
                />
                {STATUS_LABEL[s]}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

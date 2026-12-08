import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ForceGraph3D, { type ForceGraphMethods } from "react-force-graph-3d";
import * as THREE from "three";
import { type CampusEdge, type CampusNode } from "../../data/campusGraph";
import { glowIntensity, nodeColor, shouldNeonGlow, to3DCoords } from "./graphVisualUtils";

interface Graph3DViewProps {
  nodes: CampusNode[];
  edges: CampusEdge[];
  onSelect?: (node: CampusNode) => void;
}

interface Graph3DNode extends CampusNode {
  name: string;
  val: number;
  color: string;
  glow: boolean;
  intensity: number;
  fx?: number;
  fy?: number;
  fz?: number;
}

export function Graph3DView({ nodes, edges, onSelect }: Graph3DViewProps) {
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const fgRef = useRef<ForceGraphMethods | undefined>(undefined);
  const [dims, setDims] = useState({ w: 600, h: 460 });
  const [ready, setReady] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);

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

  // Defer WebGL mount until container has real dimensions (avoids blank canvas on toggle).
  useEffect(() => {
    setReady(false);
    const t = window.setTimeout(() => setReady(true), 50);
    return () => window.clearTimeout(t);
  }, [dims.w, dims.h, nodes.length]);

  // Smooth auto-rotate around the Y axis (TikTok / sci-fi feel).
  useEffect(() => {
    if (!ready || !autoRotate) return;
    let raf = 0;
    let angle = 0;
    const tick = () => {
      angle += 0.0022;
      const dist = 280;
      fgRef.current?.cameraPosition(
        { x: Math.sin(angle) * dist, y: 40, z: Math.cos(angle) * dist },
        { x: 0, y: 0, z: 0 },
        0,
      );
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ready, autoRotate, nodes.length]);

  const graphData = useMemo(
    () => ({
      nodes: nodes.map<Graph3DNode>((n) => {
        const pos = to3DCoords(n);
        return {
          ...n,
          name: n.label,
          val: n.layer === "root" ? 8 : n.layer === "building" ? 6 : 4,
          color: nodeColor(n),
          glow: shouldNeonGlow(n),
          intensity: glowIntensity(n),
          fx: pos.x,
          fy: pos.y,
          fz: pos.z,
        };
      }),
      links: edges.map((e: CampusEdge) => ({ source: e.from, target: e.to, live: e.live })),
    }),
    [nodes, edges],
  );

  const focusNode = useCallback((node: Graph3DNode) => {
    setAutoRotate(false);
    const dist = 90;
    const x = node.fx ?? 0;
    const y = node.fy ?? 0;
    const z = node.fz ?? 0;
    fgRef.current?.cameraPosition(
      { x: x + dist * 0.35, y: y + dist * 0.25, z: z + dist },
      { x, y, z },
      900,
    );
    onSelect?.(node);
  }, [onSelect]);

  const graphKey = nodes.map((n) => `${n.id}:${n.status ?? ""}`).join("|");

  return (
    <div
      ref={wrapRef}
      className="relative h-full w-full"
      style={{
        filter: "drop-shadow(0 0 18px rgba(52,211,153,0.12))",
      }}
    >
      <div className="pointer-events-auto absolute left-2 top-2 z-10 flex gap-1 font-mono text-[9px]">
        <button
          type="button"
          onClick={() => setAutoRotate((v) => !v)}
          className={`rounded border px-2 py-0.5 ${
            autoRotate
              ? "border-emerald-400/40 bg-emerald-500/15 text-emerald-300"
              : "border-white/10 bg-black/40 text-slate-400"
          }`}
        >
          {autoRotate ? "auto-rotate ON" : "auto-rotate OFF"}
        </button>
        <button
          type="button"
          onClick={() => {
            setAutoRotate(false);
            fgRef.current?.cameraPosition({ x: 0, y: 40, z: 280 }, { x: 0, y: 0, z: 0 }, 700);
          }}
          className="rounded border border-white/10 bg-black/40 px-2 py-0.5 text-slate-400 hover:text-cyan-300"
        >
          reset cam
        </button>
      </div>

      {ready && (
        <ForceGraph3D
          key={graphKey}
          ref={fgRef}
          width={dims.w}
          height={dims.h}
          graphData={graphData}
          backgroundColor="#030306"
          showNavInfo={false}
          enableNodeDrag={false}
          enableNavigationControls
          warmupTicks={60}
          cooldownTicks={0}
          nodeLabel="name"
          nodeColor={(n: object) => (n as Graph3DNode).color}
          nodeVal={(n: object) => (n as Graph3DNode).val}
          nodeOpacity={0.95}
          nodeThreeObject={(n: object) => {
            const node = n as Graph3DNode;
            const radius = node.val * 0.55;
            const group = new THREE.Group();

            const core = new THREE.Mesh(
              new THREE.SphereGeometry(radius, 20, 20),
              new THREE.MeshPhongMaterial({
                color: node.color,
                emissive: new THREE.Color(node.color),
                emissiveIntensity: node.glow ? 0.55 + node.intensity * 0.55 : 0.12,
                shininess: node.glow ? 110 : 28,
                transparent: true,
                opacity: 0.96,
              }),
            );
            group.add(core);

            if (node.glow) {
              const halo = new THREE.Mesh(
                new THREE.SphereGeometry(radius * (1.45 + node.intensity * 0.35), 16, 16),
                new THREE.MeshBasicMaterial({
                  color: node.color,
                  transparent: true,
                  opacity: 0.12 + node.intensity * 0.12,
                  depthWrite: false,
                }),
              );
              group.add(halo);

              // Outer neon ring (sci-fi accent)
              const ring = new THREE.Mesh(
                new THREE.TorusGeometry(radius * 1.75, radius * 0.06, 8, 32),
                new THREE.MeshBasicMaterial({
                  color: node.color,
                  transparent: true,
                  opacity: 0.35 + node.intensity * 0.25,
                }),
              );
              ring.rotation.x = Math.PI / 2;
              group.add(ring);
            }

            return group;
          }}
          nodeThreeObjectExtend={false}
          linkColor={(l: object) =>
            (l as { live?: boolean }).live ? "rgba(52,211,153,0.9)" : "rgba(34,211,238,0.22)"
          }
          linkWidth={(l: object) => ((l as { live?: boolean }).live ? 2.1 : 0.4)}
          linkOpacity={0.8}
          linkDirectionalParticles={(l: object) => ((l as { live?: boolean }).live ? 7 : 0)}
          linkDirectionalParticleWidth={2.6}
          linkDirectionalParticleSpeed={(l: object) => ((l as { live?: boolean }).live ? 0.008 : 0)}
          linkDirectionalParticleColor={() => "#6ee7b7"}
          onNodeClick={(n: object) => focusNode(n as Graph3DNode)}
          onEngineStop={() => {
            if (!autoRotate) {
              fgRef.current?.cameraPosition({ x: 0, y: 40, z: 280 }, { x: 0, y: 0, z: 0 }, 600);
            }
          }}
        />
      )}
    </div>
  );
}

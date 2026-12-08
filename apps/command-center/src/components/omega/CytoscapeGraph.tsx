import { useEffect, useMemo, useRef } from "react";
import CytoscapeComponent from "react-cytoscapejs";
import type { Core, ElementDefinition } from "cytoscape";
import { type CampusEdge, type CampusNode } from "../../data/campusGraph";
import { nodeColor, shouldNeonGlow, toCyCoords } from "./graphVisualUtils";

interface CytoscapeGraphProps {
  nodes: CampusNode[];
  edges: CampusEdge[];
  selectedId?: string | null;
  onSelect?: (node: CampusNode) => void;
}

export function CytoscapeGraph({ nodes, edges, selectedId, onSelect }: CytoscapeGraphProps) {
  const cyRef = useRef<Core | null>(null);
  const dashRef = useRef(0);
  const rafRef = useRef<number | null>(null);

  const elements = useMemo<ElementDefinition[]>(() => {
    const nodeEls: ElementDefinition[] = nodes.map((n) => ({
      data: {
        id: n.id,
        label: n.label,
        color: nodeColor(n),
        glow: shouldNeonGlow(n) ? "1" : "0",
        alert: n.status === "anomaly" || n.status === "warning" ? "1" : "0",
        size: n.layer === "root" ? 26 : n.layer === "building" ? 22 : 16,
      },
      position: toCyCoords(n.x, n.y),
    }));
    const edgeEls: ElementDefinition[] = edges.map((e) => ({
      data: {
        id: `${e.from}__${e.to}`,
        source: e.from,
        target: e.to,
        live: e.live ? "1" : "0",
      },
    }));
    return [...nodeEls, ...edgeEls];
  }, [nodes, edges]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    nodes.forEach((n) => {
      const el = cy.getElementById(n.id);
      if (el.nonempty()) {
        el.data("color", nodeColor(n));
        el.data("label", n.label);
        el.data("glow", shouldNeonGlow(n) ? "1" : "0");
        el.data("alert", n.status === "anomaly" || n.status === "warning" ? "1" : "0");
      }
    });
  }, [nodes]);

  const nodeSignature = nodes.map((n) => n.id).join("|");
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.layout({ name: "preset", fit: true, padding: 30 }).run();
  }, [nodeSignature]);

  // Animated dash offset on live edges → data-packet flow effect.
  useEffect(() => {
    const tick = () => {
      const cy = cyRef.current;
      if (cy) {
        dashRef.current = (dashRef.current + 0.6) % 24;
        cy.edges('[live = "1"]').style("line-dash-offset", -dashRef.current);
      }
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  return (
    <CytoscapeComponent
      elements={elements}
      layout={{ name: "preset", fit: true, padding: 30 }}
      cy={(cy: Core) => {
        cyRef.current = cy;
        cy.removeListener("tap");
        cy.on("tap", "node", (evt) => {
          const id = evt.target.id();
          const found = nodes.find((n) => n.id === id);
          if (found) onSelect?.(found);
        });
      }}
      className="h-full w-full"
      stylesheet={[
        {
          selector: "node",
          style: {
            "background-color": "data(color)",
            width: "data(size)",
            height: "data(size)",
            label: "data(label)",
            color: "#94a3b8",
            "font-size": 9,
            "font-family": "ui-monospace, monospace",
            "text-valign": "bottom",
            "text-margin-y": 4,
            "text-max-width": "90px",
            "text-wrap": "ellipsis",
            "overlay-opacity": 0,
          },
        },
        {
          selector: "node[glow = '1']",
          style: {
            "shadow-blur": 16,
            "shadow-color": "data(color)",
            "shadow-opacity": 0.95,
            "shadow-offset-x": 0,
            "shadow-offset-y": 0,
            "border-width": 2,
            "border-color": "data(color)",
            "border-opacity": 0.45,
          },
        },
        {
          selector: "node[alert = '1']",
          style: {
            "border-width": 3,
            "border-color": "data(color)",
            "border-opacity": 0.85,
            "shadow-blur": 22,
            "shadow-color": "data(color)",
            "shadow-opacity": 1,
          },
        },
        {
          selector: `node[id = '${selectedId ?? "__none__"}']`,
          style: {
            "border-width": 4,
            "border-color": "#22d3ee",
            "border-opacity": 1,
            "shadow-blur": 24,
            "shadow-color": "#22d3ee",
          },
        },
        {
          selector: "edge",
          style: {
            width: 1,
            "line-color": "rgba(34,211,238,0.22)",
            "curve-style": "straight",
            "target-arrow-shape": "none",
          },
        },
        {
          selector: "edge[live = '1']",
          style: {
            "line-color": "rgba(52,211,153,0.75)",
            "line-style": "dashed",
            "line-dash-pattern": [6, 4],
            "line-dash-offset": 0,
            width: 2,
            "target-arrow-shape": "triangle",
            "target-arrow-color": "rgba(52,211,153,0.9)",
            "arrow-scale": 0.6,
          },
        },
      ]}
    />
  );
}

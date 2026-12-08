import * as THREE from "three";
import type { CampusNode } from "../../data/campusGraph";

export interface Graph3DNode extends CampusNode {
  name: string;
  val: number;
  color: string;
  glow: boolean;
  intensity: number;
  fx?: number;
  fy?: number;
  fz?: number;
}

/** Animate emissive pulse / breathe on graph node groups each frame. */
export function animateGraphNodes(scene: THREE.Scene, t: number): void {
  scene.traverse((obj) => {
    const ud = obj.userData as {
      nodeKind?: string;
      baseEmissive?: number;
      status?: string;
    } | undefined;
    if (ud?.nodeKind !== "campus-node") return;

    const group = obj as THREE.Group;
    const core = group.children[0] as THREE.Mesh | undefined;
    const mat = core?.material as THREE.MeshPhongMaterial | undefined;
    if (!mat) return;

    const status = ud.status ?? "idle";
    const base = ud.baseEmissive ?? 0.2;

    if (status === "anomaly") {
      const pulse = 0.55 + Math.sin(t * 0.008) * 0.45;
      mat.emissiveIntensity = base + pulse * 1.4;
      group.scale.setScalar(1 + pulse * 0.08);
    } else if (status === "active" || status === "warning") {
      const breathe = 0.5 + Math.sin(t * 0.0035) * 0.5;
      mat.emissiveIntensity = base + breathe * 0.65;
      group.scale.setScalar(1 + breathe * 0.04);
    } else {
      mat.emissiveIntensity = base + Math.sin(t * 0.002 + group.id) * 0.06;
      group.scale.setScalar(1);
    }

    for (let i = 1; i < group.children.length; i++) {
      const halo = group.children[i] as THREE.Mesh;
      const hm = halo.material as THREE.MeshBasicMaterial;
      if (hm?.transparent && hm.userData.baseOpacity != null) {
        hm.opacity = (hm.userData.baseOpacity as number) * (0.85 + Math.sin(t * 0.004 + i) * 0.15);
      }
    }
  });
}

export function buildNodeGroup(node: Graph3DNode): THREE.Group {
  const radius = node.val * 0.55;
  const group = new THREE.Group();
  group.userData = {
    nodeKind: "campus-node",
    status: node.status ?? "idle",
    color: node.color,
    baseEmissive: node.glow ? 0.85 + node.intensity * 0.55 : 0.22,
  };

  const core = new THREE.Mesh(
    new THREE.SphereGeometry(radius, 28, 28),
    new THREE.MeshPhongMaterial({
      color: node.color,
      emissive: new THREE.Color(node.color),
      emissiveIntensity: group.userData.baseEmissive as number,
      shininess: node.glow ? 160 : 40,
      transparent: true,
      opacity: 0.98,
    }),
  );
  group.add(core);

  if (node.glow) {
    const mid = new THREE.Mesh(
      new THREE.SphereGeometry(radius * (1.65 + node.intensity * 0.5), 18, 18),
      new THREE.MeshBasicMaterial({
        color: node.color,
        transparent: true,
        opacity: 0.2 + node.intensity * 0.18,
        depthWrite: false,
      }),
    );
    mid.material.userData.baseOpacity = mid.material.opacity;
    group.add(mid);

    const outer = new THREE.Mesh(
      new THREE.SphereGeometry(radius * (2.4 + node.intensity * 0.6), 14, 14),
      new THREE.MeshBasicMaterial({
        color: node.color,
        transparent: true,
        opacity: 0.08 + node.intensity * 0.08,
        depthWrite: false,
      }),
    );
    outer.material.userData.baseOpacity = outer.material.opacity;
    group.add(outer);
  }

  if (node.status === "anomaly") {
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(radius * 1.8, radius * 2.2, 32),
      new THREE.MeshBasicMaterial({
        color: 0xef4444,
        transparent: true,
        opacity: 0.35,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
    );
    group.add(ring);
  }

  return group;
}

export function createGlowLink(live: boolean): THREE.Mesh {
  const color = live ? 0x34d399 : 0x22d3ee;
  const geo = new THREE.CylinderGeometry(live ? 0.42 : 0.2, live ? 0.42 : 0.2, 1, 10);
  const mat = new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity: live ? 0.92 : 0.38,
  });
  const mesh = new THREE.Mesh(geo, mat);

  const haloGeo = new THREE.CylinderGeometry(live ? 0.85 : 0.45, live ? 0.85 : 0.45, 1, 10);
  const haloMat = new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity: live ? 0.22 : 0.1,
    depthWrite: false,
  });
  mesh.add(new THREE.Mesh(haloGeo, haloMat));

  return mesh;
}

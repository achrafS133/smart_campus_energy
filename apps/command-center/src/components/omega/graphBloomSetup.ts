import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import type { ForceGraphMethods } from "react-force-graph-3d";

export interface GraphBloomHandle {
  cleanup: () => void;
  resize: (w: number, h: number) => void;
  tick: (t: number) => void;
}

/**
 * Attach UnrealBloomPass, depth fog, lights, and a pulsating hex floor to ForceGraph3D.
 */
export function setupGraphBloom(
  fg: ForceGraphMethods | undefined,
  width: number,
  height: number,
): GraphBloomHandle | undefined {
  if (!fg) return undefined;

  const renderer = fg.renderer() as THREE.WebGLRenderer;
  const scene = fg.scene() as THREE.Scene;
  const camera = fg.camera() as THREE.PerspectiveCamera;

  if (!renderer || !scene || !camera) return undefined;

  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.45;

  scene.fog = new THREE.FogExp2(0x020818, 0.0028);

  if (!scene.getObjectByName("cyber-ambient-light")) {
    const ambient = new THREE.AmbientLight(0x0ea5e9, 0.35);
    ambient.name = "cyber-ambient-light";
    scene.add(ambient);
    const key = new THREE.PointLight(0x22d3ee, 2.2, 900);
    key.position.set(120, 180, 80);
    key.name = "cyber-key-light";
    scene.add(key);
    const rim = new THREE.PointLight(0xa855f7, 1.4, 700);
    rim.position.set(-140, 60, -120);
    rim.name = "cyber-rim-light";
    scene.add(rim);
  }

  const existingFloor = scene.getObjectByName("cyber-hex-floor");
  if (existingFloor) {
    existingFloor.parent?.remove(existingFloor);
  }

  const gridGroup = new THREE.Group();
  gridGroup.name = "cyber-hex-floor";

  const gridSize = 720;
  const fine = new THREE.GridHelper(gridSize, 36, 0x22d3ee, 0x0c4a6e);
  fine.material.opacity = 0.28;
  (fine.material as THREE.Material).transparent = true;
  fine.position.y = -88;
  gridGroup.add(fine);

  const coarse = new THREE.GridHelper(gridSize, 12, 0x67e8f9, 0x0369a1);
  coarse.material.opacity = 0.14;
  (coarse.material as THREE.Material).transparent = true;
  coarse.position.y = -87.5;
  gridGroup.add(coarse);

  const floorGeo = new THREE.PlaneGeometry(gridSize, gridSize);
  const floorMat = new THREE.MeshBasicMaterial({
    color: 0x010510,
    transparent: true,
    opacity: 0.42,
    side: THREE.DoubleSide,
  });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -89;
  gridGroup.add(floor);

  scene.add(gridGroup);

  const composer = new EffectComposer(renderer);
  composer.setSize(width, height);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(width, height), 2.35, 0.42, 0.58);
  composer.addPass(bloom);

  const origRender = renderer.render.bind(renderer);
  let usingComposer = true;
  // EffectComposer.render() calls renderer.render internally — guard against recursion.
  let inComposerPass = false;

  renderer.render = (s: THREE.Object3D, c: THREE.Camera) => {
    if (inComposerPass) {
      origRender(s, c);
      return;
    }
    if (usingComposer && s === scene && c === camera) {
      inComposerPass = true;
      try {
        composer.render();
      } finally {
        inComposerPass = false;
      }
      return;
    }
    origRender(s, c);
  };

  const tick = (t: number) => {
    const pulse = 0.5 + Math.sin(t * 0.0018) * 0.5;
    fine.material.opacity = 0.18 + pulse * 0.16;
    coarse.material.opacity = 0.08 + pulse * 0.1;
    gridGroup.position.y = Math.sin(t * 0.0009) * 1.5;
  };

  return {
    resize(w: number, h: number) {
      composer.setSize(w, h);
      bloom.setSize(w, h);
    },
    tick,
    cleanup() {
      usingComposer = false;
      renderer.render = origRender;
      scene.remove(gridGroup);
      scene.fog = null;
      fine.geometry.dispose();
      (fine.material as THREE.Material).dispose();
      coarse.geometry.dispose();
      (coarse.material as THREE.Material).dispose();
      floorGeo.dispose();
      floorMat.dispose();
      composer.dispose();
    },
  };
}

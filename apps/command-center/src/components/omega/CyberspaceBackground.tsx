import { useEffect, useRef } from "react";

interface Star {
  x: number;
  y: number;
  z: number;
  size: number;
  alpha: number;
  hue: number;
  twinkle: number;
}

interface Dust {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  alpha: number;
  hue: number;
}

/**
 * Full-viewport deep-space backdrop: layered nebula, parallax starfield,
 * mouse-reactive cosmic dust, and a CSS 3D hex-grid floor.
 */
export function CyberspaceBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const mouseRef = useRef({ x: 0.5, y: 0.5, tx: 0.5, ty: 0.5 });
  const parallaxRef = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf = 0;
    let w = 0;
    let h = 0;
    let t0 = performance.now();
    const stars: Star[] = [];
    const dust: Dust[] = [];
    const STAR_COUNT = 480;
    const DUST_COUNT = 160;

    const resize = () => {
      w = canvas.width = window.innerWidth;
      h = canvas.height = window.innerHeight;
    };

    const seed = () => {
      stars.length = 0;
      dust.length = 0;
      for (let i = 0; i < STAR_COUNT; i++) {
        stars.push({
          x: Math.random() * w,
          y: Math.random() * h,
          z: Math.random(),
          size: Math.random() * 1.6 + 0.2,
          alpha: Math.random() * 0.75 + 0.12,
          hue: Math.random() > 0.8 ? 280 + Math.random() * 40 : 185 + Math.random() * 35,
          twinkle: Math.random() * Math.PI * 2,
        });
      }
      for (let i = 0; i < DUST_COUNT; i++) {
        dust.push({
          x: Math.random() * w,
          y: Math.random() * h,
          vx: (Math.random() - 0.5) * 0.45,
          vy: (Math.random() - 0.5) * 0.45,
          size: Math.random() * 2.4 + 0.6,
          alpha: Math.random() * 0.4 + 0.06,
          hue: Math.random() > 0.45 ? 190 + Math.random() * 30 : 265 + Math.random() * 25,
        });
      }
    };

    const onMove = (e: MouseEvent) => {
      mouseRef.current.tx = e.clientX / w;
      mouseRef.current.ty = e.clientY / h;
    };

    const tick = (now: number) => {
      const elapsed = (now - t0) * 0.001;
      ctx.clearRect(0, 0, w, h);

      const m = mouseRef.current;
      m.x += (m.tx - m.x) * 0.06;
      m.y += (m.ty - m.y) * 0.06;
      parallaxRef.current.x += (m.x - 0.5 - parallaxRef.current.x) * 0.04;
      parallaxRef.current.y += (m.y - 0.5 - parallaxRef.current.y) * 0.04;

      const mx = m.x * w;
      const my = m.y * h;
      const px = parallaxRef.current.x * 40;
      const py = parallaxRef.current.y * 30;

      for (const s of stars) {
        const depth = 0.3 + s.z * 0.7;
        const sx = ((s.x + px * depth * 2 + elapsed * (8 + s.z * 14)) % (w + 40)) - 20;
        const sy = ((s.y + py * depth * 2 + elapsed * (3 + s.z * 6)) % (h + 40)) - 20;
        const tw = 0.65 + Math.sin(elapsed * 2.2 + s.twinkle) * 0.35;
        ctx.beginPath();
        ctx.arc(sx, sy, s.size * depth, 0, Math.PI * 2);
        ctx.fillStyle = `hsla(${s.hue}, 88%, ${72 + s.z * 18}%, ${s.alpha * tw})`;
        ctx.fill();
      }

      for (const p of dust) {
        const dx = mx - p.x;
        const dy = my - p.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = Math.max(0, 180 - dist) * 0.0012;
        p.vx += (dx / dist) * force - p.vx * 0.018;
        p.vy += (dy / dist) * force - p.vy * 0.018;
        p.x += p.vx + px * 0.02;
        p.y += p.vy + py * 0.02;
        if (p.x < -10) p.x = w + 10;
        if (p.x > w + 10) p.x = -10;
        if (p.y < -10) p.y = h + 10;
        if (p.y > h + 10) p.y = -10;

        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fillStyle = `hsla(${p.hue}, 95%, 68%, ${p.alpha})`;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size * 3, 0, Math.PI * 2);
        ctx.fillStyle = `hsla(${p.hue}, 100%, 58%, ${p.alpha * 0.12})`;
        ctx.fill();
      }

      raf = requestAnimationFrame(tick);
    };

    resize();
    seed();
    const onResize = () => {
      resize();
      seed();
    };
    window.addEventListener("resize", onResize);
    window.addEventListener("mousemove", onMove);
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("mousemove", onMove);
    };
  }, []);

  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden>
      <div className="absolute inset-0 bg-[#000008]" />
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse 100% 70% at 10% 15%, rgba(49,46,129,0.55), transparent 58%), radial-gradient(ellipse 80% 55% at 88% 78%, rgba(76,29,149,0.42), transparent 52%), radial-gradient(ellipse 60% 45% at 52% 42%, rgba(12,74,110,0.38), transparent 62%), radial-gradient(ellipse 40% 30% at 30% 85%, rgba(30,27,75,0.5), transparent 55%)",
        }}
      />
      <div
        className="absolute inset-0 animate-nebula-drift opacity-70"
        style={{
          background:
            "radial-gradient(ellipse 45% 35% at 72% 28%, rgba(34,211,238,0.14), transparent 68%), radial-gradient(ellipse 38% 28% at 18% 68%, rgba(168,85,247,0.16), transparent 65%), radial-gradient(ellipse 30% 22% at 55% 88%, rgba(59,130,246,0.1), transparent 60%)",
        }}
      />
      <div
        className="absolute inset-0 animate-nebula-drift-reverse opacity-40"
        style={{
          background:
            "radial-gradient(ellipse 50% 40% at 40% 20%, rgba(236,72,153,0.06), transparent 70%)",
          animationDuration: "24s",
        }}
      />

      <canvas ref={canvasRef} className="absolute inset-0 h-full w-full mix-blend-screen" />

      <div className="hex-grid-floor absolute bottom-0 left-0 right-0 h-[52%]" />
      <div
        className="absolute inset-x-0 bottom-0 h-[55%]"
        style={{
          background: "linear-gradient(to top, rgba(0,0,8,0.85) 0%, transparent 100%)",
        }}
      />
    </div>
  );
}

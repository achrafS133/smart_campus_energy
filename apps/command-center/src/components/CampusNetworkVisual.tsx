export function CampusNetworkVisual() {
  return (
    <div className="relative mx-auto aspect-square w-full max-w-[320px]" aria-hidden>
      {/* Outer ring */}
      <div className="absolute inset-0 animate-spin-slow rounded-full border border-dashed border-white/10" />
      <div className="absolute inset-4 animate-spin-slow rounded-full border border-gold/20 [animation-direction:reverse]" />

      {/* Center hub */}
      <div className="absolute left-1/2 top-1/2 flex h-20 w-20 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-2xl border border-gold/40 bg-gradient-to-br from-gold/20 to-brand/20 shadow-glow backdrop-blur-sm">
        <svg className="h-10 w-10 text-gold-light" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>

      {/* Orbiting nodes */}
      {[
        { label: "IoT", angle: 0, color: "bg-accent-cyan" },
        { label: "ML", angle: 72, color: "bg-accent-violet" },
        { label: "API", angle: 144, color: "bg-brand" },
        { label: "AI", angle: 216, color: "bg-gold" },
        { label: "Ops", angle: 288, color: "bg-accent-emerald" },
      ].map(({ label, angle, color }) => {
        const rad = (angle * Math.PI) / 180;
        const r = 42;
        const x = 50 + r * Math.cos(rad - Math.PI / 2);
        const y = 50 + r * Math.sin(rad - Math.PI / 2);
        return (
          <div
            key={label}
            className="absolute flex flex-col items-center gap-1"
            style={{ left: `${x}%`, top: `${y}%`, transform: "translate(-50%, -50%)" }}
          >
            <div
              className={`flex h-10 w-10 items-center justify-center rounded-xl ${color}/20 ring-1 ring-white/10 backdrop-blur-sm`}
            >
              <span className={`h-2 w-2 rounded-full ${color} animate-pulse-soft`} />
            </div>
            <span className="text-2xs font-semibold uppercase tracking-wider text-slate-500">
              {label}
            </span>
          </div>
        );
      })}

      {/* Connection lines SVG */}
      <svg className="absolute inset-0 h-full w-full" viewBox="0 0 100 100">
        {[0, 72, 144, 216, 288].map((angle) => {
          const rad = (angle * Math.PI) / 180;
          const r = 42;
          const x = 50 + r * Math.cos(rad - Math.PI / 2);
          const y = 50 + r * Math.sin(rad - Math.PI / 2);
          return (
            <line
              key={angle}
              x1="50"
              y1="50"
              x2={x}
              y2={y}
              stroke="rgba(201,162,39,0.15)"
              strokeWidth="0.3"
              strokeDasharray="2 2"
            />
          );
        })}
      </svg>

      {/* Pulse ring */}
      <div className="absolute left-1/2 top-1/2 h-24 w-24 -translate-x-1/2 -translate-y-1/2 animate-ping-slow rounded-full border border-gold/20 opacity-30" />
    </div>
  );
}

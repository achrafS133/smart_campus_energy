import { PROFILE_LABELS, type StackProfile } from "../config/toolRegistry";

interface MetricsStripProps {
  profile: StackProfile;
  totalTools: number;
  onlineCount: number;
  checkingCount: number;
}

function ProgressRing({ pct, color }: { pct: number; color: string }) {
  const r = 18;
  const circ = 2 * Math.PI * r;
  const offset = circ - (pct / 100) * circ;
  return (
    <svg className="h-12 w-12 -rotate-90" viewBox="0 0 44 44" aria-hidden>
      <circle cx="22" cy="22" r={r} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="3" />
      <circle
        cx="22"
        cy="22"
        r={r}
        fill="none"
        stroke={color}
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray={circ}
        strokeDashoffset={offset}
        className="transition-all duration-700"
      />
    </svg>
  );
}

export function MetricsStrip({
  profile,
  totalTools,
  onlineCount,
  checkingCount,
}: MetricsStripProps) {
  const healthPct = totalTools > 0 ? Math.round((onlineCount / totalTools) * 100) : 0;

  const metrics = [
    {
      label: "Stack",
      value: PROFILE_LABELS[profile],
      sub: "Environnement actif",
      ring: null as number | null,
      ringColor: "",
    },
    {
      label: "Services",
      value: String(totalTools),
      sub: "Outils configurés",
      ring: 100,
      ringColor: "#0176D3",
    },
    {
      label: "En ligne",
      value: String(onlineCount),
      sub: `${healthPct}% opérationnels`,
      ring: healthPct,
      ringColor: "#34D399",
      accent: "text-accent-emerald",
    },
    {
      label: "Scan",
      value: String(checkingCount),
      sub: "Vérification…",
      ring: checkingCount > 0 ? 60 : 0,
      ringColor: "#F0D060",
      accent: "text-gold-light",
    },
  ];

  return (
    <div className="mb-12 grid grid-cols-2 gap-4 lg:grid-cols-4">
      {metrics.map((m) => (
        <div
          key={m.label}
          className="glass-panel group flex items-center gap-4 p-5 transition-all duration-300 hover:border-gold/20 hover:shadow-glow"
        >
          {m.ring != null ? (
            <ProgressRing pct={m.ring} color={m.ringColor} />
          ) : (
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gold/10 ring-1 ring-gold/20">
              <span className="text-lg">⚙</span>
            </div>
          )}
          <div className="min-w-0">
            <p className="text-2xs font-bold uppercase tracking-[0.12em] text-slate-500">
              {m.label}
            </p>
            <p
              className={`mt-0.5 truncate font-display text-xl font-bold text-white ${m.accent ?? ""}`}
            >
              {m.value}
            </p>
            <p className="text-2xs text-slate-600">{m.sub}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

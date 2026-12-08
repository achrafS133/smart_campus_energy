import { PROFILE_LABELS, type StackProfile } from "../../config/toolRegistry";

interface EditorialMetricsBarProps {
  profile: StackProfile;
  totalTools: number;
  onlineCount: number;
  checkingCount: number;
}

export function EditorialMetricsBar({
  profile,
  totalTools,
  onlineCount,
  checkingCount,
}: EditorialMetricsBarProps) {
  const healthPct = totalTools > 0 ? Math.round((onlineCount / totalTools) * 100) : 0;

  const metrics = [
    { value: String(totalTools).padStart(2, "0"), label: "Services" },
    { value: String(onlineCount).padStart(2, "0"), label: "En ligne" },
    { value: `${healthPct}%`, label: "Opérationnel" },
    { value: PROFILE_LABELS[profile].split(" ")[0], label: "Stack actif" },
  ];

  return (
    <div
      id="stack"
      className="editorial-metrics -mx-4 scroll-mt-28 border-y border-white/[0.06] sm:-mx-6 lg:-mx-8"
    >
      <div className="grid grid-cols-2 divide-x divide-white/[0.06] lg:grid-cols-4">
        {metrics.map((m) => (
          <div
            key={m.label}
            className="group px-6 py-10 transition-colors duration-500 hover:bg-white/[0.02] sm:px-10 lg:py-14"
          >
            <p className="font-display text-4xl font-light tracking-tight text-white transition-colors duration-500 group-hover:text-gold-light lg:text-5xl">
              {m.value}
            </p>
            <p className="editorial-eyebrow mt-3 !tracking-[0.32em]">{m.label}</p>
          </div>
        ))}
      </div>
      {checkingCount > 0 ? (
        <p className="border-t border-white/[0.04] px-6 py-2 text-center text-[10px] uppercase tracking-[0.25em] text-slate-600 sm:px-10">
          {checkingCount} service{checkingCount > 1 ? "s" : ""} en vérification
        </p>
      ) : null}
    </div>
  );
}

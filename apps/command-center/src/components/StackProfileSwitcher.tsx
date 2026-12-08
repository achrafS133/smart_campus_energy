import type { StackProfile } from "../config/toolRegistry";
import { PROFILE_LABELS, toolRegistry } from "../config/toolRegistry";

interface StackProfileSwitcherProps {
  profile: StackProfile;
  onChange: (profile: StackProfile) => void;
}

const PROFILE_META: Record<
  StackProfile,
  { desc: string; gradient: string }
> = {
  batch: {
    desc: "Smart-Eng · LightGBM, drift PSI, Cloud Run",
    gradient: "from-brand/20 to-brand/5",
  },
  iot: {
    desc: "MQTT, HorizonX, Spark, Feast",
    gradient: "from-accent-cyan/20 to-accent-cyan/5",
  },
  full: {
    desc: "Union batch + IoT (conflits ports)",
    gradient: "from-accent-violet/20 to-gold/5",
  },
};

export function StackProfileSwitcher({
  profile,
  onChange,
}: StackProfileSwitcherProps) {
  return (
    <div className="glass-panel overflow-hidden p-0">
      <div className="border-b border-white/[0.06] px-6 py-4">
        <p className="eyebrow mb-1">Configuration</p>
        <h3 className="font-display text-lg font-bold text-white">
          Environnement de déploiement
        </h3>
      </div>

      <div className="grid gap-3 p-4 sm:grid-cols-3">
        {toolRegistry.profiles.map((p) => {
          const meta = PROFILE_META[p];
          const active = profile === p;
          return (
            <button
              key={p}
              type="button"
              onClick={() => onChange(p)}
              className={`group relative overflow-hidden rounded-2xl border p-5 text-left transition-all duration-300 ${
                active
                  ? "border-gold/40 bg-gradient-to-br shadow-glow " + meta.gradient
                  : "border-white/[0.06] bg-white/[0.02] hover:border-white/15 hover:bg-white/[0.04]"
              }`}
            >
              {active ? (
                <div className="pointer-events-none absolute right-3 top-3 h-2 w-2 rounded-full bg-gold shadow-[0_0_8px_rgba(201,162,39,0.8)]" />
              ) : null}
              <p
                className={`font-display text-sm font-bold ${active ? "text-gold-light" : "text-white"}`}
              >
                {PROFILE_LABELS[p]}
              </p>
              <p className="mt-1 text-2xs leading-relaxed text-slate-500">{meta.desc}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}

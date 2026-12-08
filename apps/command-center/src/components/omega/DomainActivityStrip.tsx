import { useMemo } from "react";
import { PIPELINE_ACTIVITY } from "../../data/campusObjectives";
import type { HorizonxSnapshot } from "../../types/horizonx";

interface DomainActivityStripProps {
  snapshot?: HorizonxSnapshot | null;
}

export function DomainActivityStrip({ snapshot }: DomainActivityStripProps) {
  const domains = useMemo(() => {
    if (!snapshot) return PIPELINE_ACTIVITY;
    const msgLevel = Math.min(1, (snapshot.total_messages ?? 0) / 400);
    const roomLevel = Math.min(1, (snapshot.active_rooms ?? 0) / 22);
    return PIPELINE_ACTIVITY.map((d) => {
      if (d.id === "sensors") return { ...d, intensity: Math.max(0.3, msgLevel) };
      if (d.id === "kafka") return { ...d, intensity: Math.max(0.25, msgLevel * 0.8) };
      if (d.id === "api") return { ...d, intensity: Math.max(0.4, roomLevel) };
      return d;
    });
  }, [snapshot]);

  return (
    <footer className="border-t border-white/8 bg-slate-950/50 px-4 py-3">
      <p className="mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
        Pipeline activity
      </p>
      <div className="flex h-10 items-end gap-1">
        {domains.map((d) => (
          <div key={d.id} className="flex flex-1 flex-col items-center gap-1">
            <div
              className="w-full max-w-[56px] rounded-t bg-gradient-to-t from-cyan-800/80 to-cyan-400/40 transition-[height] duration-500"
              style={{ height: `${Math.max(8, d.intensity * 100)}%` }}
              title={`${d.label} · ${Math.round(d.intensity * 100)}%`}
            />
            <span className="truncate text-[8px] text-slate-500">{d.label}</span>
          </div>
        ))}
      </div>
    </footer>
  );
}

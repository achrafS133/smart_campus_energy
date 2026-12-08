import { X } from "lucide-react";
import {
  CAMPUS_PROJECTS,
  MACRO_OBJECTIVES,
  MATURITY_SCORES,
  MESO_OBJECTIVES,
  MICRO_OBJECTIVES,
  type ObjectiveItem,
  type CampusProject,
  type ProjectStatus,
} from "../../data/campusObjectives";
import { useHiddenObjectives } from "../../hooks/useHiddenObjectives";

const STATUS_LABEL: Record<ProjectStatus, string> = {
  actif: "ACTIF",
  ralenti: "RALENTI",
  en_mouvement: "EN MOUVEMENT",
};

const STATUS_CLASS: Record<ProjectStatus, string> = {
  actif: "text-emerald-400 border-emerald-500/40 shadow-[0_0_8px_rgba(52,211,153,0.3)]",
  ralenti: "text-slate-500 border-white/10",
  en_mouvement: "text-cyan-300 border-cyan-500/50 animate-pulse shadow-[0_0_10px_rgba(34,211,238,0.35)]",
};

function DismissButton({ onDismiss }: { onDismiss: () => void }) {
  return (
    <button
      type="button"
      onClick={onDismiss}
      title="Masquer"
      aria-label="Masquer"
      className="shrink-0 rounded border border-transparent p-0.5 text-slate-600 opacity-0 transition-all hover:border-cyan-400/30 hover:bg-cyan-400/10 hover:text-cyan-300 group-hover:opacity-100 focus:opacity-100 focus:outline-none focus-visible:border-cyan-400/40"
    >
      <X className="h-3 w-3" strokeWidth={2.5} />
    </button>
  );
}

function ObjectiveColumn({
  title,
  items,
  onHide,
}: {
  title: string;
  items: ObjectiveItem[];
  onHide: (id: string) => void;
}) {
  if (items.length === 0) return null;

  return (
    <div className="min-w-0 flex-1">
      <p className="mb-2 text-[10px] font-bold uppercase tracking-widest text-slate-500">{title}</p>
      <ul className="space-y-1.5">
        {items.map((o) => (
          <li key={o.id} className="group flex items-start gap-1.5 text-[11px] leading-snug">
            <span
              className={`mt-0.5 h-3 w-3 shrink-0 border ${
                o.done ? "border-emerald-500 bg-emerald-500/30 shadow-[0_0_6px_rgba(52,211,153,0.4)]" : "border-cyan-400/25"
              }`}
            />
            <span className={`min-w-0 flex-1 ${o.done ? "text-slate-500/80" : "text-slate-300"}`}>{o.label}</span>
            <DismissButton onDismiss={() => onHide(o.id)} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function filterVisible<T extends { id: string; hidden?: boolean }>(
  items: T[],
  isHidden: (id: string) => boolean,
): T[] {
  return items.filter((item) => !item.hidden && !isHidden(item.id));
}

export function ObjectiveTracker() {
  const { hideItem, isHidden, hiddenIds, restoreAll } = useHiddenObjectives();

  const macro = filterVisible(MACRO_OBJECTIVES, isHidden);
  const meso = filterVisible(MESO_OBJECTIVES, isHidden);
  const micro = filterVisible(MICRO_OBJECTIVES, isHidden);
  const projects = filterVisible(CAMPUS_PROJECTS, isHidden);

  const globalMaturity = Math.round(MATURITY_SCORES.reduce((a, b) => a + b.value, 0) / MATURITY_SCORES.length);
  const hasHidden = hiddenIds.size > 0;

  return (
    <aside className="hud-panel flex h-full flex-col gap-4 overflow-y-auto border-y-0 border-r-0 p-3 font-mono text-xs">
      <div className="flex items-center justify-between gap-2">
        <p className="hud-title">Objectifs & projets</p>
        {hasHidden && (
          <button
            type="button"
            onClick={restoreAll}
            className="shrink-0 border border-cyan-400/20 px-1.5 py-0.5 text-[9px] uppercase tracking-wider text-cyan-400/70 transition-colors hover:border-cyan-400/40 hover:text-cyan-300"
          >
            Restaurer
          </button>
        )}
      </div>

      {(macro.length > 0 || meso.length > 0 || micro.length > 0) && (
        <div className="flex gap-2">
          <ObjectiveColumn title="Macro" items={macro} onHide={hideItem} />
          <ObjectiveColumn title="Meso" items={meso} onHide={hideItem} />
          <ObjectiveColumn title="Micro" items={micro} onHide={hideItem} />
        </div>
      )}

      {projects.length > 0 && (
        <div>
          <p className="mb-2 text-[10px] uppercase tracking-widest text-slate-500">Projets actifs</p>
          <ul className="space-y-1">
            {projects.map((p: CampusProject) => (
              <li key={p.id} className="group flex items-center justify-between gap-2 border-b border-cyan-400/10 py-1.5">
                <span className="min-w-0 truncate text-slate-300">{p.name}</span>
                <div className="flex shrink-0 items-center gap-1">
                  <span className={`rounded border px-1.5 py-0.5 text-[9px] ${STATUS_CLASS[p.status]}`}>
                    {STATUS_LABEL[p.status]}
                  </span>
                  <DismissButton onDismiss={() => hideItem(p.id)} />
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div>
        <p className="mb-2 text-[10px] uppercase tracking-widest text-slate-500">Maturité globale</p>
        <div className="flex items-center gap-3">
          <div
            className="relative flex h-14 w-14 items-center justify-center rounded-full border-2 border-cyan-400/50 shadow-[0_0_20px_rgba(34,211,238,0.25)]"
            style={{
              background: `conic-gradient(#22d3ee ${globalMaturity * 3.6}deg, rgba(255,255,255,0.05) 0)`,
            }}
          >
            <span className="hud-led rounded-full bg-slate-950/80 px-1 text-sm">{globalMaturity}</span>
          </div>
          <div className="flex-1 space-y-1">
            {MATURITY_SCORES.map((m) => (
              <div key={m.label}>
                <div className="flex justify-between text-[10px] text-slate-500">
                  <span>{m.label}</span>
                  <span className="hud-led text-[10px]">{m.value}%</span>
                </div>
                <div className="h-1 bg-white/5">
                  <div
                    className="h-full bg-gradient-to-r from-cyan-600 to-cyan-300 shadow-[0_0_8px_rgba(34,211,238,0.5)]"
                    style={{ width: `${m.value}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </aside>
  );
}

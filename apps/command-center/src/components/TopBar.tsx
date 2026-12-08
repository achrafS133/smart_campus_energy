import { NavLink } from "react-router-dom";
import { PROFILE_LABELS } from "../config/toolRegistry";
import { usePortal } from "../context/PortalContext";

interface TopBarProps {
  onOpenChatbot: () => void;
}

const NAV = [
  { to: "/", label: "Accueil", end: true },
  { to: "/command-center", label: "Ω Center" },
  { to: "/monitoring", label: "Monitoring" },
  { to: "/ml-apis", label: "ML & APIs" },
  { to: "/iot-stream", label: "IoT" },
  { to: "/settings", label: "Settings" },
];

export function TopBar({ onOpenChatbot }: TopBarProps) {
  const { profile } = usePortal();

  return (
    <header className="sticky top-0 z-50 border-b border-white/[0.06] bg-navy-deep/80 shadow-nav backdrop-blur-2xl">
      <div className="border-b border-white/[0.04] bg-gradient-to-r from-navy-suit/80 via-navy-panel/40 to-navy-suit/80">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-2 sm:px-6 lg:px-8">
          <p className="flex items-center gap-2 text-2xs font-medium text-slate-500">
            <span className="h-1 w-1 rounded-full bg-accent-emerald animate-pulse-soft" />
            PFE Smart Campus Energy · UMI / UM6P
          </p>
          <span className="rounded-full border border-gold/20 bg-gold/10 px-3 py-0.5 text-2xs font-bold uppercase tracking-[0.1em] text-gold-light">
            {PROFILE_LABELS[profile]}
          </span>
        </div>
      </div>

      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between gap-4">
          <NavLink to="/" className="group flex shrink-0 items-center gap-3 py-4">
            <div className="relative flex h-11 items-center gap-2.5 rounded-xl border border-white/[0.1] bg-white/[0.04] px-3 transition-all duration-300 group-hover:border-gold/30 group-hover:shadow-glow">
              <div className="pointer-events-none absolute inset-0 rounded-xl bg-gradient-to-r from-gold/0 to-gold/5 opacity-0 transition-opacity group-hover:opacity-100" />
              <img src="/assets/logos/umi-mark.svg" alt="UMI" className="relative h-5 w-auto" />
              <span className="relative h-4 w-px bg-white/10" />
              <img src="/assets/logos/um6p-mark.svg" alt="UM6P" className="relative h-5 w-auto" />
            </div>
            <div className="hidden min-w-0 sm:block">
              <p className="font-display text-sm font-extrabold tracking-tight text-white">
                Smart Campus Hub
              </p>
              <p className="text-2xs font-medium text-slate-500">Operations Portal</p>
            </div>
          </NavLink>

          <nav className="hidden flex-1 items-center justify-center gap-8 lg:flex" aria-label="Navigation">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `nav-link-enterprise${isActive ? " active" : ""}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <button type="button" onClick={onOpenChatbot} className="btn-primary-gold shrink-0 !py-2.5 !text-xs sm:!text-sm">
            ✦ AIDA
          </button>
        </div>

        <nav className="flex gap-1 overflow-x-auto border-t border-white/[0.04] pb-px lg:hidden" aria-label="Navigation mobile">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `whitespace-nowrap px-3 py-3 text-xs font-semibold transition-colors ${
                  isActive ? "border-b-2 border-gold text-gold-light" : "text-slate-400"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}

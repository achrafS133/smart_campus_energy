import { NavLink } from "react-router-dom";

const FOOTER_LINKS = [
  { to: "/", label: "Accueil" },
  { to: "/monitoring", label: "Monitoring" },
  { to: "/settings", label: "Settings" },
];

const TECH_STACK = ["Grafana", "Prometheus", "MLflow", "FastAPI", "Kafka", "HorizonX", "Graph-RAG"];

export function SiteFooter() {
  return (
    <footer className="relative mt-16 border-t border-white/[0.06]">
      <div className="accent-line absolute left-0 right-0 top-0" />

      {/* Tech marquee strip */}
      <div className="overflow-hidden border-b border-white/[0.04] bg-navy-suit/30 py-3">
        <div className="flex animate-[shimmer_20s_linear_infinite] gap-12 whitespace-nowrap px-4">
          {[...TECH_STACK, ...TECH_STACK].map((tech, i) => (
            <span
              key={`${tech}-${i}`}
              className="text-2xs font-semibold uppercase tracking-[0.2em] text-slate-600"
            >
              {tech}
            </span>
          ))}
        </div>
      </div>

      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2">
              <img src="/assets/logos/umi-mark.svg" alt="" className="h-6 opacity-70" />
              <img src="/assets/logos/um6p-mark.svg" alt="" className="h-6 opacity-70" />
            </div>
            <p className="mt-4 font-display text-lg font-bold text-white">Smart Campus Hub</p>
            <p className="mt-2 max-w-xs text-sm leading-relaxed text-slate-500">
              Portail opérationnel PFE — énergie campus intelligente. UMI · UM6P · 2025–2026.
            </p>
          </div>

          <div>
            <p className="eyebrow mb-4">Navigation</p>
            <ul className="space-y-2.5">
              {FOOTER_LINKS.map((link) => (
                <li key={link.to}>
                  <NavLink
                    to={link.to}
                    className="text-sm text-slate-400 transition-colors hover:text-gold-light"
                  >
                    {link.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="eyebrow mb-4">Projet</p>
            <p className="font-display font-semibold text-white">Achraf ER-RAHOUTI</p>
            <p className="mt-2 text-sm text-slate-500">Campus Energy Advisor · Graph-RAG Multi-agent</p>
            <div className="mt-4 inline-flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2">
              <span className="h-1.5 w-1.5 rounded-full bg-accent-emerald" />
              <span className="text-2xs text-slate-500">PFE 2025–2026</span>
            </div>
          </div>
        </div>

        <div className="accent-line mt-10" />
        <p className="mt-6 text-center text-2xs text-slate-600">
          © 2025–2026 Smart Campus Energy · Conçu pour l&apos;excellence opérationnelle
        </p>
      </div>
    </footer>
  );
}

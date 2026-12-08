import Image from "next/image"
import Link from "next/link"
import { meta } from "@/lib/registry"

const TECH = ["Grafana", "Prometheus", "MLflow", "FastAPI", "Kafka", "HorizonX", "Graph-RAG", "EMQX", "Spark", "MinIO", "Feast"]

const NAV = [
  { href: "/", label: "Accueil" },
  { href: "/monitoring", label: "Monitoring" },
  { href: "/ml-apis", label: "ML & APIs" },
  { href: "/iot-stream", label: "IoT" },
  { href: "/settings", label: "Paramètres" },
]

export function SiteFooter() {
  return (
    <footer className="relative mt-24 border-t border-gold/10 bg-navy/70">
      <div className="overflow-hidden border-b border-border/40 py-3">
        <div className="flex w-max marquee-track">
          {[...TECH, ...TECH].map((t, i) => (
            <span
              key={i}
              className="mx-8 flex items-center gap-2 whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground"
            >
              <span className="h-1 w-1 rounded-full bg-gold" />
              {t}
            </span>
          ))}
        </div>
      </div>

      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-3">
        <div>
          <div className="mb-4 flex items-center gap-2">
            <Image src="/assets/logos/umi-mark.svg" alt="" width={24} height={24} className="opacity-80" />
            <Image src="/assets/logos/um6p-mark.svg" alt="" width={24} height={24} className="opacity-80" />
          </div>
          <p className="font-display text-xl font-bold text-foreground">Smart Campus Hub</p>
          <p className="mt-2 max-w-xs text-sm leading-relaxed text-muted-foreground">
            Portail opérationnel unifié — Smart Campus Energy · {meta.institution}
          </p>
        </div>

        <div>
          <h4 className="mb-4 text-[11px] font-bold uppercase tracking-[0.2em] text-gold-bright">Navigation</h4>
          <ul className="grid grid-cols-2 gap-2.5">
            {NAV.map((item) => (
              <li key={item.href}>
                <Link href={item.href} className="text-sm text-muted-foreground transition-colors hover:text-gold-bright">
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h4 className="mb-4 text-[11px] font-bold uppercase tracking-[0.2em] text-gold-bright">Projet</h4>
          <dl className="space-y-2.5 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-muted-foreground">PFE</dt>
              <dd className="font-medium text-foreground">{meta.year}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted-foreground">Étudiant</dt>
              <dd className="font-medium text-foreground">{meta.student}</dd>
            </div>
          </dl>
        </div>
      </div>

      <div className="border-t border-border/40 py-6">
        <p className="text-center text-xs text-muted-foreground">
          © {meta.year} Smart Campus Hub — {meta.student} · {meta.institution}
        </p>
      </div>
    </footer>
  )
}

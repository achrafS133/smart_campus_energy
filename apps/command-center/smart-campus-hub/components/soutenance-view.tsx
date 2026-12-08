"use client"

import { useState } from "react"
import { ArrowUpRight, Check, ChevronLeft, ChevronRight, PlayCircle, Presentation } from "lucide-react"
import { cn } from "@/lib/utils"
import { chatbot, tools, categoryLabel, type Tool } from "@/lib/registry"
import { CATEGORY_THEME } from "@/lib/category-theme"
import { ToolIcon } from "@/components/tool-icon"
import { StatusBadge } from "@/components/status-badge"

interface Step {
  id: string
  label: string
  hint: string
  target: "intro" | "chatbot" | string
  note: string
}

const STEPS: Step[] = [
  { id: "intro", label: "Introduction", hint: "Contexte & objectifs", target: "intro", note: "Présentation du projet Smart Campus Hub, du périmètre énergétique et de l'architecture globale." },
  { id: "advisor", label: "Campus Energy Advisor", hint: "Démonstration IA", target: "chatbot", note: "Interroger le conseiller multi-agents Graph-RAG sur la consommation et les optimisations." },
  { id: "horizonx", label: "HorizonX", hint: "Supervision IoT", target: "horizonx", note: "Piloter les scénarios énergétiques et visualiser les capteurs connectés du campus." },
  { id: "grafana", label: "Grafana", hint: "Tableaux de bord", target: "grafana", note: "Parcourir les dashboards d'observabilité et les séries temporelles de consommation." },
  { id: "fastapi", label: "FastAPI", hint: "Passerelle API", target: "fastapi", note: "Démontrer les endpoints de prédiction et l'agrégation des données énergétiques." },
  { id: "mlflow", label: "MLflow", hint: "Tracking ML", target: "mlflow", note: "Montrer le suivi des expériences et le registre des modèles de prévision." },
  { id: "prometheus", label: "Prometheus", hint: "Métriques", target: "prometheus", note: "Exposer la collecte des métriques systèmes et applicatives en temps réel." },
  { id: "docs", label: "Architecture & Docs", hint: "Conclusion", target: "architecture-docs", note: "Conclure sur l'architecture technique, les choix de conception et les perspectives." },
]

function findTool(id: string): Tool | undefined {
  return tools.find((t) => t.id === id)
}

export function SoutenanceView() {
  const [active, setActive] = useState(0)
  const step = STEPS[active]

  const isIntro = step.target === "intro"
  const isChatbot = step.target === "chatbot"
  const tool = !isIntro && !isChatbot ? findTool(step.target) : undefined

  const launchUrl = isChatbot ? chatbot.url : tool?.url
  const theme = tool ? CATEGORY_THEME[tool.category] : CATEGORY_THEME.docs

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 sm:px-6 lg:grid-cols-[300px_1fr]">
      {/* Stepper sidebar */}
      <aside className="lg:sticky lg:top-28 lg:self-start">
        <div className="rounded-xl border border-border glass-panel p-4">
          <div className="mb-4 flex items-center gap-2 px-1">
            <Presentation className="h-4 w-4 text-cobalt-bright" />
            <h2 className="font-display text-sm font-semibold text-foreground">Déroulé du jury</h2>
          </div>
          <ol className="flex flex-col gap-1">
            {STEPS.map((s, i) => {
              const done = i < active
              const current = i === active
              return (
                <li key={s.id}>
                  <button
                    type="button"
                    onClick={() => setActive(i)}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition-colors duration-150",
                      current ? "bg-gold/12 text-foreground ring-1 ring-gold/25" : "text-muted-foreground hover:bg-secondary/50 hover:text-foreground",
                    )}
                  >
                    <span
                      className={cn(
                        "grid h-6 w-6 shrink-0 place-items-center rounded-full border text-[11px] font-semibold",
                        current
                          ? "border-gold bg-gold text-navy"
                          : done
                            ? "border-online/40 bg-online/10 text-online"
                            : "border-border text-muted-foreground",
                      )}
                    >
                      {done ? <Check className="h-3.5 w-3.5" /> : i + 1}
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium">{s.label}</span>
                      <span className="block truncate text-[11px] text-muted-foreground">{s.hint}</span>
                    </span>
                  </button>
                </li>
              )
            })}
          </ol>
        </div>
      </aside>

      {/* Main panel */}
      <div className="flex flex-col gap-6">
        <div className="flex items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            Étape <span className="font-semibold text-gold-bright">{active + 1}</span> / {STEPS.length}
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setActive((a) => Math.max(0, a - 1))}
              disabled={active === 0}
              className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-2 text-sm font-medium text-foreground transition-colors duration-150 hover:border-cobalt/40 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" /> Précédent
            </button>
            <button
              type="button"
              onClick={() => setActive((a) => Math.min(STEPS.length - 1, a + 1))}
              disabled={active === STEPS.length - 1}
              className="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-2 text-sm font-medium text-foreground transition-colors duration-150 hover:border-cobalt/40 disabled:opacity-40"
            >
              Suivant <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="relative overflow-hidden rounded-2xl border border-border glass-panel p-6 md:p-8">
          <div
            aria-hidden
            className="absolute right-0 top-0 h-48 w-48 rounded-full blur-3xl"
            style={{ background: `radial-gradient(circle, ${isIntro ? "rgba(240,208,96,0.16)" : `${theme.color}22`}, transparent 70%)` }}
          />

          {isIntro ? (
            <div className="relative">
              <span className="inline-flex items-center gap-2 rounded-full border border-cobalt/30 bg-cobalt/10 px-3 py-1 text-[11px] font-medium uppercase tracking-[0.18em] text-cobalt-bright">
                Smart Campus Hub
              </span>
              <h3 className="mt-4 font-display text-2xl font-bold text-foreground md:text-3xl">Introduction & contexte</h3>
              <p className="mt-3 max-w-2xl leading-relaxed text-muted-foreground">{step.note}</p>
              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                {[
                  { k: "Objectif", v: "Superviser et optimiser l'énergie du campus" },
                  { k: "Approche", v: "Plateforme unifiée IoT · ML · IA" },
                  { k: "Livrable", v: "Portail opérationnel & conseiller IA" },
                ].map((c) => (
                  <div key={c.k} className="rounded-xl border border-border bg-secondary/30 p-4">
                    <p className="text-[11px] uppercase tracking-[0.16em] text-cobalt-bright">{c.k}</p>
                    <p className="mt-1 text-sm text-foreground">{c.v}</p>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="relative">
              <div className="mb-4 flex flex-wrap items-center gap-3">
                <span
                  className="grid h-12 w-12 place-items-center rounded-xl border"
                  style={{
                    borderColor: `${isChatbot ? "#2563eb" : theme.color}55`,
                    backgroundColor: `${isChatbot ? "#2563eb" : theme.color}1a`,
                    color: isChatbot ? "#60a5fa" : theme.color,
                  }}
                >
                  <ToolIcon name={isChatbot ? chatbot.icon : (tool?.icon ?? "server")} className="h-6 w-6" />
                </span>
                <div>
                  <h3 className="font-display text-2xl font-bold text-foreground">{isChatbot ? chatbot.name : tool?.name}</h3>
                  <p className="text-sm text-muted-foreground">
                    {isChatbot ? "Application phare · IA" : categoryLabel(tool!.category)} · localhost:
                    {isChatbot ? chatbot.port : tool?.port}
                  </p>
                </div>
                <StatusBadge id={isChatbot ? chatbot.id : (tool?.id ?? "")} latency className="ml-auto" />
              </div>
              <p className="max-w-2xl leading-relaxed text-muted-foreground">{step.note}</p>
              <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground/80">
                {isChatbot ? chatbot.description : tool?.description}
              </p>
            </div>
          )}

          <div className="relative mt-8 flex flex-wrap items-center gap-3">
            {launchUrl && (
              <a
                href={launchUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex items-center gap-2 rounded-xl btn-gold"
              >
                <PlayCircle className="h-4 w-4" />
                Lancer la démo
                <ArrowUpRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </a>
            )}
            {active < STEPS.length - 1 && (
              <button
                type="button"
                onClick={() => setActive((a) => a + 1)}
                className="inline-flex items-center gap-1 rounded-xl border border-border px-5 py-3 text-sm font-medium text-foreground transition-colors duration-150 hover:border-cobalt/40 hover:text-cobalt-bright"
              >
                Étape suivante <ChevronRight className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

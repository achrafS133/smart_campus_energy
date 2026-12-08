"use client"

import { AlertTriangle, CheckCircle2, Copy, Link2 } from "lucide-react"
import { useState } from "react"
import { cn } from "@/lib/utils"
import { chatbot, meta, tools } from "@/lib/registry"
import { ProfileSwitcher } from "@/components/profile-switcher"

const WATCHED_PORTS = [3000, 5000, 8000, 8080, 9090]

function servicesOnPort(port: number) {
  return tools.filter((t) => t.port === port).map((t) => t.name)
}

export function SettingsView() {
  const [copied, setCopied] = useState(false)

  const copyUrl = async () => {
    try {
      await navigator.clipboard.writeText(chatbot.url)
      setCopied(true)
      setTimeout(() => setCopied(false), 1600)
    } catch {
      /* clipboard unavailable */
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
      {/* Profile */}
      <section className="mb-14">
        <div className="mb-5">
          <h2 className="font-display text-xl font-semibold text-foreground">Profil de stack actif</h2>
          <p className="text-sm text-muted-foreground">
            Le profil sélectionné détermine les services affichés dans l&apos;ensemble du portail.
          </p>
        </div>
        <ProfileSwitcher />
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Port conflict table */}
        <section className="rounded-xl border border-border glass-panel p-5">
          <h3 className="font-display text-base font-semibold text-foreground">Conflits de ports</h3>
          <p className="mb-4 text-sm text-muted-foreground">
            Ports locaux surveillés. Un conflit apparaît lorsque plusieurs services partagent le même port.
          </p>
          <div className="overflow-hidden rounded-lg border border-border">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-secondary/40 text-left text-xs uppercase tracking-wider text-muted-foreground">
                  <th className="px-4 py-3 font-medium">Port</th>
                  <th className="px-4 py-3 font-medium">Services</th>
                  <th className="px-4 py-3 font-medium">État</th>
                </tr>
              </thead>
              <tbody>
                {WATCHED_PORTS.map((port) => {
                  const services = servicesOnPort(port)
                  const conflict = services.length > 1
                  return (
                    <tr key={port} className="border-b border-border/60 last:border-0">
                      <td className="px-4 py-3 font-mono text-foreground">{port}</td>
                      <td className="px-4 py-3 text-muted-foreground">{services.length ? services.join(", ") : "—"}</td>
                      <td className="px-4 py-3">
                        <span
                          className={cn(
                            "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium",
                            conflict
                              ? "border-degraded/30 bg-degraded/10 text-degraded"
                              : "border-online/30 bg-online/10 text-online",
                          )}
                        >
                          {conflict ? <AlertTriangle className="h-3 w-3" /> : <CheckCircle2 className="h-3 w-3" />}
                          {conflict ? "Conflit" : "Libre"}
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-muted-foreground">
            Les conflits sont attendus entre profils distincts (batch vs IoT) et ne surviennent pas simultanément.
          </p>
        </section>

        {/* Chatbot URL config */}
        <section className="flex flex-col gap-6">
          <div className="rounded-xl border border-cobalt/30 glass-panel p-5">
            <h3 className="flex items-center gap-2 font-display text-base font-semibold text-foreground">
              <Link2 className="h-4 w-4 text-cobalt-bright" />
              Configuration du chatbot
            </h3>
            <p className="mb-4 mt-1 text-sm text-muted-foreground">
              URL externe ouverte par le bouton « Lancer le chatbot » (nouvel onglet).
            </p>
            <div className="flex items-center gap-2 rounded-lg border border-border bg-navy-soft px-3 py-2.5">
              <code className="flex-1 truncate font-mono text-sm text-cobalt-bright">{chatbot.url}</code>
              <button
                type="button"
                onClick={copyUrl}
                className="inline-flex items-center gap-1.5 rounded-md border border-border bg-secondary/60 px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors duration-150 hover:border-cobalt/40"
              >
                {copied ? <CheckCircle2 className="h-3.5 w-3.5 text-online" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? "Copié" : "Copier"}
              </button>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg border border-border bg-secondary/30 p-3">
                <p className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">Port</p>
                <p className="mt-1 font-mono text-foreground">{chatbot.port}</p>
              </div>
              <div className="rounded-lg border border-border bg-secondary/30 p-3">
                <p className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">Cible</p>
                <p className="mt-1 text-foreground">Nouvel onglet</p>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-border glass-panel p-5">
            <h3 className="font-display text-base font-semibold text-foreground">Informations du projet</h3>
            <dl className="mt-3 space-y-2.5 text-sm">
              {[
                ["Projet", meta.project],
                ["Institution", meta.institution],
                ["Étudiant", meta.student],
                ["Année", meta.year],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 border-b border-border/50 pb-2.5 last:border-0 last:pb-0">
                  <dt className="text-muted-foreground">{k}</dt>
                  <dd className="text-right font-medium text-foreground">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
      </div>
    </div>
  )
}

"use client"

import { useCallback, useEffect, useState } from "react"
import { MessageSquare, Phone, X } from "lucide-react"
import { meta } from "@/lib/registry"

/** Placeholder — replace with real support line in production */
export const SUPPORT_PHONE = "+212600000000"
export const SUPPORT_PHONE_DISPLAY = "+212 600 000 000"

const CHATBOT_URL = meta.chatbotUrl || "http://localhost:8091/"

export function SupportWidget() {
  const [open, setOpen] = useState(false)

  const openAdvisor = useCallback(() => {
    window.open(CHATBOT_URL, "_blank", "noopener,noreferrer")
    setOpen(false)
  }, [])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false)
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [open])

  return (
    <div className="fixed bottom-6 right-6 z-[60] flex flex-col items-end gap-3">
      {open ? (
        <div
          className="flex w-[min(100vw-3rem,17rem)] animate-in flex-col gap-2 duration-300 slide-in-from-bottom-5"
          role="menu"
          aria-label="Support rapide"
        >
          <button
            type="button"
            role="menuitem"
            onClick={openAdvisor}
            className="group flex items-center gap-3 rounded-xl border border-white/10 bg-slate-800/90 px-4 py-3 text-left shadow-lg backdrop-blur-md transition-all duration-200 hover:border-gold/40 hover:bg-slate-800 hover:shadow-[0_0_24px_rgba(201,162,39,0.12)]"
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gold/15 text-gold-bright ring-1 ring-gold/25 transition-colors group-hover:bg-gold/25">
              <MessageSquare className="h-4 w-4" strokeWidth={2} />
            </span>
            <span>
              <span className="block text-sm font-semibold text-white">Campus Energy Advisor</span>
              <span className="block text-[11px] text-slate-400">Chatbot IA · nouvel onglet</span>
            </span>
          </button>

          <a
            href={`tel:${SUPPORT_PHONE}`}
            role="menuitem"
            className="group flex items-center gap-3 rounded-xl border border-white/10 bg-slate-800/90 px-4 py-3 text-left shadow-lg backdrop-blur-md transition-all duration-200 hover:border-gold/40 hover:bg-slate-800 hover:shadow-[0_0_24px_rgba(201,162,39,0.12)]"
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gold/15 text-gold-bright ring-1 ring-gold/25 transition-colors group-hover:bg-gold/25">
              <Phone className="h-4 w-4" strokeWidth={2} />
            </span>
            <span>
              <span className="block text-sm font-semibold text-white">Contacter le Support</span>
              <span className="block text-[11px] text-slate-400">{SUPPORT_PHONE_DISPLAY}</span>
            </span>
          </a>
        </div>
      ) : null}

      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label={open ? "Fermer le menu support" : "Ouvrir le menu support"}
        className="relative flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-gold to-gold-bright text-navy shadow-[0_0_0_1px_rgba(201,162,39,0.25),0_8px_40px_rgba(201,162,39,0.2)] transition-all duration-300 hover:scale-105 hover:shadow-[0_0_32px_rgba(201,162,39,0.5)] active:scale-95"
      >
        <span
          className={`absolute transition-all duration-300 ${open ? "rotate-90 scale-100 opacity-100" : "rotate-0 scale-0 opacity-0"}`}
        >
          <X className="h-6 w-6" strokeWidth={2.5} />
        </span>
        <span
          className={`absolute transition-all duration-300 ${open ? "rotate-90 scale-0 opacity-0" : "rotate-0 scale-100 opacity-100"}`}
        >
          <MessageSquare className="h-6 w-6" strokeWidth={2} />
        </span>

        {!open ? (
          <span className="absolute right-1 top-1 flex h-3 w-3">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
            <span className="relative inline-flex h-3 w-3 rounded-full border-2 border-navy bg-emerald-400" />
          </span>
        ) : null}
      </button>
    </div>
  )
}

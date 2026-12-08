"use client"

import Image from "next/image"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { useState } from "react"
import { Activity, CircleDot, Menu, Sparkles, X } from "lucide-react"
import { cn } from "@/lib/utils"
import { useHealth } from "@/hooks/use-health"
import { useProfile } from "@/hooks/use-profile"
import { meta, profiles, chatbot } from "@/lib/registry"

const NAV = [
  { href: "/", label: "Accueil" },
  { href: "/monitoring", label: "Monitoring" },
  { href: "/ml-apis", label: "ML & APIs" },
  { href: "/iot-stream", label: "IoT" },
  { href: "/settings", label: "Paramètres" },
]

export function TopBar() {
  const pathname = usePathname()
  const [open, setOpen] = useState(false)
  const { scanCount, lastScan } = useHealth()
  const { profile } = useProfile()
  const profileLabel = profiles.find((p) => p.id === profile)?.label ?? profile

  return (
    <header className="sticky top-0 z-40">
      <div className="border-b border-gold/10 bg-navy/90 backdrop-blur-xl">
        <div className="mx-auto flex h-8 max-w-7xl items-center justify-between px-4 text-[11px] text-muted-foreground sm:px-6">
          <span className="hidden items-center gap-1.5 sm:flex">
            <CircleDot className="h-3 w-3 text-online" />
            {meta.institution} — Smart Campus Energy
          </span>
          <span className="flex items-center gap-3">
            <span className="hidden rounded-full border border-gold/25 bg-gold/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-gold-bright sm:inline">
              {profileLabel}
            </span>
            <span className="flex items-center gap-1.5">
              <Activity className="h-3 w-3 text-gold-bright" />
              {scanCount} scans
            </span>
            <span className="hidden sm:inline">
              {lastScan ? lastScan.toLocaleTimeString("fr-FR") : "—"}
            </span>
          </span>
        </div>
      </div>

      <div className="border-b border-border/60 bg-navy/75 backdrop-blur-2xl">
        <div className="mx-auto flex h-[4.25rem] max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/" className="group flex shrink-0 items-center gap-3">
            <div className="flex h-10 items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-2.5 transition-all group-hover:border-gold/30 group-hover:shadow-[0_0_20px_-6px_rgba(201,162,39,0.35)]">
              <Image src="/assets/logos/umi-mark.svg" alt="UMI" width={28} height={28} className="h-5 w-auto" />
              <span className="h-4 w-px bg-white/10" />
              <Image src="/assets/logos/um6p-mark.svg" alt="UM6P" width={28} height={28} className="h-5 w-auto" />
            </div>
            <div className="hidden leading-tight sm:block">
              <p className="font-display text-sm font-extrabold tracking-tight text-foreground">
                Smart Campus Hub
              </p>
              <p className="text-[10px] font-medium uppercase tracking-[0.2em] text-muted-foreground">
                Operations Portal
              </p>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 lg:flex">
            {NAV.map((item) => {
              const active = pathname === item.href
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "relative px-3.5 py-2 text-sm font-medium transition-colors",
                    active ? "text-foreground" : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {item.label}
                  {active && (
                    <span className="absolute inset-x-3 -bottom-px h-0.5 rounded-full bg-gradient-to-r from-transparent via-gold to-transparent" />
                  )}
                </Link>
              )
            })}
          </nav>

          <div className="flex items-center gap-2">
            <a
              href={chatbot.url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-gold hidden !py-2.5 !text-xs sm:inline-flex"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Campus Energy Advisor
            </a>
            <button
              type="button"
              aria-label="Menu"
              onClick={() => setOpen((o) => !o)}
              className="grid h-9 w-9 place-items-center rounded-lg border border-border lg:hidden"
            >
              {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {open && (
          <nav className="border-t border-border/50 px-4 pb-3 pt-2 lg:hidden">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className={cn(
                  "block rounded-lg px-3 py-2.5 text-sm font-medium",
                  pathname === item.href
                    ? "bg-gold/10 text-gold-bright"
                    : "text-muted-foreground hover:bg-secondary",
                )}
              >
                {item.label}
              </Link>
            ))}
            <a
              href={chatbot.url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-gold mt-2 w-full !text-xs"
            >
              Campus Energy Advisor
            </a>
          </nav>
        )}
      </div>
    </header>
  )
}

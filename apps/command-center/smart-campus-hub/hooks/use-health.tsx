"use client"

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react"
import type { HealthStatus } from "@/lib/registry"

interface HealthEntry {
  status: HealthStatus
  latencyMs?: number
  checkedAt?: string
}

interface HealthContextValue {
  health: Record<string, HealthEntry>
  scanCount: number
  lastScan: Date | null
  refresh: () => void
}

const HealthContext = createContext<HealthContextValue | null>(null)

const POLL_INTERVAL = 30_000

export function HealthProvider({
  proxies,
  children,
}: {
  proxies: { id: string; healthProxy?: string }[]
  children: React.ReactNode
}) {
  const [health, setHealth] = useState<Record<string, HealthEntry>>({})
  const [scanCount, setScanCount] = useState(0)
  const [lastScan, setLastScan] = useState<Date | null>(null)
  const proxiesRef = useRef(proxies)
  proxiesRef.current = proxies

  const refresh = useCallback(async () => {
    const list = proxiesRef.current.filter((p) => p.healthProxy)
    const results = await Promise.all(
      list.map(async (p) => {
        try {
          const res = await fetch(p.healthProxy as string, { cache: "no-store" })
          const data = await res.json()
          return [p.id, { status: data.status as HealthStatus, latencyMs: data.latencyMs, checkedAt: data.checkedAt }] as const
        } catch {
          return [p.id, { status: "unknown" as HealthStatus }] as const
        }
      }),
    )
    setHealth(Object.fromEntries(results))
    setScanCount((c) => c + 1)
    setLastScan(new Date())
  }, [])

  useEffect(() => {
    refresh()
    const interval = setInterval(refresh, POLL_INTERVAL)
    return () => clearInterval(interval)
  }, [refresh])

  const value = useMemo(() => ({ health, scanCount, lastScan, refresh }), [health, scanCount, lastScan, refresh])

  return <HealthContext.Provider value={value}>{children}</HealthContext.Provider>
}

export function useHealth() {
  const ctx = useContext(HealthContext)
  if (!ctx) throw new Error("useHealth must be used within HealthProvider")
  return ctx
}

export function useToolHealth(id: string): HealthEntry {
  const { health } = useHealth()
  return health[id] ?? { status: "unknown" }
}

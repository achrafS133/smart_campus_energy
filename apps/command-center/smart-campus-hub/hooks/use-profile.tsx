"use client"

import { createContext, useContext, useEffect, useMemo, useState } from "react"
import type { ProfileId } from "@/lib/registry"

interface ProfileContextValue {
  profile: ProfileId
  setProfile: (p: ProfileId) => void
}

const ProfileContext = createContext<ProfileContextValue | null>(null)

export function ProfileProvider({ children }: { children: React.ReactNode }) {
  const [profile, setProfile] = useState<ProfileId>("full")

  // Persist selection across navigation within the session
  useEffect(() => {
    const stored = typeof window !== "undefined" ? window.sessionStorage.getItem("sch-profile") : null
    if (stored === "batch" || stored === "iot" || stored === "full") setProfile(stored)
  }, [])

  useEffect(() => {
    if (typeof window !== "undefined") window.sessionStorage.setItem("sch-profile", profile)
  }, [profile])

  const value = useMemo(() => ({ profile, setProfile }), [profile])
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>
}

export function useProfile() {
  const ctx = useContext(ProfileContext)
  if (!ctx) throw new Error("useProfile must be used within ProfileProvider")
  return ctx
}

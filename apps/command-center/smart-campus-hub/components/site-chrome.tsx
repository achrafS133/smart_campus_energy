"use client"

import { Background } from "@/components/background"
import { TopBar } from "@/components/top-bar"
import { SiteFooter } from "@/components/site-footer"
import { SupportWidget } from "@/components/support-widget"
import { HealthProvider } from "@/hooks/use-health"
import { ProfileProvider } from "@/hooks/use-profile"
import { chatbot, tools } from "@/lib/registry"

const PROXIES = [
  { id: chatbot.id, healthProxy: chatbot.healthProxy },
  ...tools.map((t) => ({ id: t.id, healthProxy: t.healthProxy })),
]

export function SiteChrome({ children }: { children: React.ReactNode }) {
  return (
    <ProfileProvider>
      <HealthProvider proxies={PROXIES}>
        <Background />
        <div className="flex min-h-dvh flex-col">
          <TopBar />
          <main className="flex-1">{children}</main>
          <SiteFooter />
          <SupportWidget />
        </div>
      </HealthProvider>
    </ProfileProvider>
  )
}

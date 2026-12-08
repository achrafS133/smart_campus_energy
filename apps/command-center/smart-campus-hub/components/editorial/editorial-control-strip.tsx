"use client"

import { ProfileSwitcher } from "@/components/profile-switcher"

export function EditorialControlStrip() {
  return (
    <div className="border-b border-border/60 px-4 py-12 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.32em] text-gold-bright">
            Configuration
          </p>
          <h2 className="mt-4 font-display text-2xl font-bold uppercase tracking-tight text-foreground md:text-3xl">
            Profil de stack
          </h2>
        </div>
        <ProfileSwitcher />
      </div>
    </div>
  )
}

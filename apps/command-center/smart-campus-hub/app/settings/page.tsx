import { PageHero } from "@/components/page-hero"
import { SettingsView } from "@/components/settings-view"

export default function SettingsPage() {
  return (
    <div>
      <PageHero
        eyebrow="Configuration"
        title="Paramètres"
        description="Gestion du profil de stack, surveillance des conflits de ports locaux et configuration de l'URL du Campus Energy Advisor."
      />
      <SettingsView />
    </div>
  )
}

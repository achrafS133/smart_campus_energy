import { PageHero } from "@/components/page-hero"
import { ProfileSwitcher } from "@/components/profile-switcher"
import { ToolSections } from "@/components/tool-sections"

export default function MonitoringPage() {
  return (
    <div>
      <PageHero
        eyebrow="Observabilité"
        title="Monitoring & Observabilité"
        description="Tableaux de bord, métriques et supervision temps réel de l'infrastructure et de la consommation énergétique du campus."
      />
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="mb-10">
          <ProfileSwitcher />
        </div>
        <ToolSections only={["monitoring"]} />
      </div>
    </div>
  )
}

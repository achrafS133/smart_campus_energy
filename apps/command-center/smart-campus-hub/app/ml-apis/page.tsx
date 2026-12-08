import { PageHero } from "@/components/page-hero"
import { ProfileSwitcher } from "@/components/profile-switcher"
import { ToolSections } from "@/components/tool-sections"

export default function MlApisPage() {
  return (
    <div>
      <PageHero
        eyebrow="Machine Learning"
        title="ML & APIs"
        description="Registre de modèles, suivi d'expériences, feature store et passerelles d'inférence exposant les prédictions énergétiques."
      />
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="mb-10">
          <ProfileSwitcher />
        </div>
        <ToolSections only={["ml-apis"]} />
      </div>
    </div>
  )
}

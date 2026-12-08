import { PageHero } from "@/components/page-hero"
import { SoutenanceView } from "@/components/soutenance-view"

export default function SoutenancePage() {
  return (
    <div>
      <PageHero
        eyebrow="Mode présentation"
        title="Soutenance"
        description="Parcours de démonstration structuré pour le jury : huit étapes guidées, du contexte du projet à l'architecture, avec lancement direct de chaque outil."
      />
      <SoutenanceView />
    </div>
  )
}

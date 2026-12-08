import { PageHero } from "@/components/page-hero"
import { ProfileSwitcher } from "@/components/profile-switcher"
import { ToolSections } from "@/components/tool-sections"

export default function IotStreamPage() {
  return (
    <div>
      <PageHero
        eyebrow="Temps réel"
        title="IoT & Streaming"
        description="Ingestion des capteurs, brokers MQTT, traitement distribué et stockage objet pour les flux énergétiques temps réel du campus."
      />
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="mb-10">
          <ProfileSwitcher />
        </div>
        <ToolSections only={["iot-stream"]} />
      </div>
    </div>
  )
}

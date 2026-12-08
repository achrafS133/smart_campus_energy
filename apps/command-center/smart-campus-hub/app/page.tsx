import { CinematicHero } from "@/components/editorial/cinematic-hero"
import { EditorialControlStrip } from "@/components/editorial/editorial-control-strip"
import { EditorialMetricsBar } from "@/components/editorial/editorial-metrics-bar"
import { EditorialSplitSection } from "@/components/editorial/editorial-split-section"
import { ProjectObjectiveHero } from "@/components/editorial/project-objective-hero"
import { StatusBadge } from "@/components/status-badge"
import { CHATBOT_IMAGE, MISSION_SECTION, PROJECT_OBJECTIVE } from "@/lib/home-editorial"
import { chatbot } from "@/lib/registry"
import { EditorialStackSections } from "@/components/editorial/editorial-stack-sections"

export default function HomePage() {
  const { key: _missionKey, ...missionProps } = MISSION_SECTION

  return (
    <div>
      <CinematicHero
        eyebrow="Smart Campus Energy · UMI / UM6P"
        title="Portail opérationnel"
        highlight="Unifié & intelligent"
        description="Supervision énergétique, IoT, ML et conseiller IA — infrastructure campus pilotée en temps réel."
      >
        <a href={chatbot.url} target="_blank" rel="noopener noreferrer" className="btn-gold btn-editorial">
          Campus Energy Advisor
        </a>
        <ProjectObjectiveHero>
          <p className="text-[10px] font-semibold uppercase tracking-[0.28em] text-gold-bright">
            {PROJECT_OBJECTIVE.label}
          </p>
          <p className="mt-2 text-sm font-light leading-relaxed text-muted-foreground">
            {PROJECT_OBJECTIVE.summary}
          </p>
          <a
            href={PROJECT_OBJECTIVE.anchor}
            className="mt-3 inline-block text-[11px] font-semibold uppercase tracking-[0.2em] text-gold-bright transition-colors hover:text-foreground"
          >
            Découvrir l&apos;architecture →
          </a>
        </ProjectObjectiveHero>
      </CinematicHero>

      <EditorialMetricsBar />
      <EditorialControlStrip />

      <EditorialSplitSection
        id="objectif"
        index="01"
        {...missionProps}
        imagePosition="right"
        gradient="left"
      />

      <EditorialSplitSection
        index="02"
        eyebrow="Solution phare · IA"
        title={chatbot.name}
        headline="CAMPUS ENERGY ADVISOR"
        description={chatbot.description}
        stackPoints={chatbot.tags}
        imageUrl={CHATBOT_IMAGE.url}
        imageAlt={CHATBOT_IMAGE.alt}
        imagePosition="left"
        gradient="right"
        featured
      >
        <div className="mt-12 flex flex-wrap items-center gap-8 border-t border-border/60 pt-8">
          <a href={chatbot.url} target="_blank" rel="noopener noreferrer" className="btn-gold btn-editorial">
            Lancer le chatbot
          </a>
          <a
            href={chatbot.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-[11px] font-semibold uppercase tracking-[0.2em] text-muted-foreground transition-colors hover:text-gold-bright"
          >
            Nouvel onglet →
          </a>
          <StatusBadge id={chatbot.id} latency />
        </div>
      </EditorialSplitSection>

      <EditorialStackSections />
    </div>
  )
}

import { useMemo } from "react";
import { CinematicHero } from "../components/editorial/CinematicHero";
import { EditorialControlStrip } from "../components/editorial/EditorialControlStrip";
import { EditorialMetricsBar } from "../components/editorial/EditorialMetricsBar";
import { EditorialSplitSection } from "../components/editorial/EditorialSplitSection";
import { EditorialToolList } from "../components/editorial/EditorialToolList";
import { ServiceStatusBadge } from "../components/ServiceStatusBadge";
import { ProjectObjectiveHero } from "../components/editorial/ProjectObjectiveHero";
import {
  CATEGORY_EDITORIAL,
  CHATBOT_IMAGE,
  MISSION_SECTION,
  PROJECT_OBJECTIVE,
} from "../config/homeEditorial";
import {
  getChatbotTool,
  getToolsByCategory,
  getToolsForProfile,
  type ToolCategory,
} from "../config/toolRegistry";
import { usePortal } from "../context/PortalContext";

const SECTION_ORDER: Exclude<ToolCategory, "hero">[] = [
  "iot-stream",
  "ml-apis",
  "monitoring",
  "docs",
];

export function HomePage() {
  const { profile, setProfile, openChatbot, getHealth, getLatency } = usePortal();
  const chatbot = getChatbotTool();
  const allTools = getToolsForProfile(profile).filter((t) => t.id !== "chatbot");

  const { onlineCount, checkingCount } = useMemo(() => {
    let online = 0;
    let checking = 0;
    for (const tool of [chatbot, ...allTools]) {
      if (!tool.healthProxy) continue;
      const s = getHealth(tool);
      if (s === "up") online++;
      if (s === "checking") checking++;
    }
    return { onlineCount: online, checkingCount: checking };
  }, [chatbot, allTools, getHealth]);

  const activeSections = SECTION_ORDER.filter(
    (key) => getToolsByCategory(profile, key).length > 0,
  );

  const { key: _missionKey, ...missionProps } = MISSION_SECTION;

  return (
    <div className="-mt-8 pb-0">
      <CinematicHero
        eyebrow="Smart Campus Energy · UMI / UM6P"
        title="Portail opérationnel"
        highlight="Unifié & intelligent"
        description="Supervision énergétique, IoT, ML et conseiller IA — infrastructure campus pilotée en temps réel."
      >
        <button type="button" onClick={openChatbot} className="btn-editorial-primary">
          Campus Energy Advisor
        </button>
        <ProjectObjectiveHero>
          <p className="editorial-eyebrow">{PROJECT_OBJECTIVE.label}</p>
          <p className="mt-2 text-sm font-light leading-relaxed text-slate-400">
            {PROJECT_OBJECTIVE.summary}
          </p>
          <a
            href={PROJECT_OBJECTIVE.anchor}
            className="mt-3 inline-block text-[11px] font-semibold uppercase tracking-[0.2em] text-gold transition-colors hover:text-gold-light"
          >
            Découvrir l&apos;architecture →
          </a>
        </ProjectObjectiveHero>
      </CinematicHero>

      <EditorialMetricsBar
        profile={profile}
        totalTools={allTools.length + 1}
        onlineCount={onlineCount}
        checkingCount={checkingCount}
      />

      <EditorialControlStrip profile={profile} onChange={setProfile} />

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
        stackPoints={["Graph-RAG", "Multi-agent", "Analyse campus", "UMI / UM6P"]}
        imageUrl={CHATBOT_IMAGE.url}
        imageAlt={CHATBOT_IMAGE.alt}
        imagePosition="left"
        gradient="right"
        featured
      >
        <div className="mt-12 flex flex-wrap items-center gap-8 border-t border-white/[0.08] pt-8">
          <button type="button" onClick={openChatbot} className="btn-editorial-primary">
            Lancer le chatbot
          </button>
          <a
            href={chatbot.url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-editorial-link"
          >
            Nouvel onglet →
          </a>
          <ServiceStatusBadge
            status={getHealth(chatbot)}
            latencyMs={getLatency(chatbot)}
          />
        </div>
      </EditorialSplitSection>

      {activeSections.map((key, index) => {
        const editorial = CATEGORY_EDITORIAL[key];
        const tools = getToolsByCategory(profile, key);
        const sectionIndex = String(index + 3).padStart(2, "0");
        return (
          <EditorialSplitSection
            key={key}
            index={sectionIndex}
            eyebrow={editorial.eyebrow}
            title={editorial.title}
            headline={editorial.headline}
            description={editorial.description}
            stackPoints={editorial.stackPoints}
            imageUrl={editorial.imageUrl}
            imageAlt={editorial.imageAlt}
            imagePosition={index % 2 === 0 ? "right" : "left"}
            gradient={editorial.gradient}
          >
            <EditorialToolList
              tools={tools}
              getHealth={getHealth}
              getLatency={getLatency}
            />
          </EditorialSplitSection>
        );
      })}
    </div>
  );
}

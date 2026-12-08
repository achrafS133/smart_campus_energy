import { useMemo, useState } from "react";
import { PageHero } from "../components/PageHero";
import { ServiceStatusBadge } from "../components/ServiceStatusBadge";
import { ToolCard } from "../components/ToolCard";
import {
  getSoutenanceSteps,
  resolveSoutenanceTool,
  type SoutenanceStep,
  type StackProfile,
  type ToolDefinition,
} from "../config/toolRegistry";
import { usePortal } from "../context/PortalContext";
import { SoutenanceLayout } from "../layouts/SoutenanceLayout";
import type { HealthStatus } from "../services/healthCheck";

export function SoutenancePage() {
  const { profile, getHealth, getLatency } = usePortal();
  const steps = useMemo(() => getSoutenanceSteps(profile), [profile]);
  const [activeStepId, setActiveStepId] = useState(steps[0]?.id ?? "intro");

  const activeStep = steps.find((s) => s.id === activeStepId) ?? steps[0];
  const activeTool = activeStep
    ? resolveSoutenanceTool(activeStep, profile)
    : null;

  const criticalTools = steps
    .map((step) => resolveSoutenanceTool(step, profile))
    .filter((tool): tool is ToolDefinition => tool != null);

  return (
    <div className="animate-fade-up">
      <PageHero
        eyebrow="Mode présentation"
        title="Soutenance & démonstration jury"
        description="Parcours guidé pas à pas — ouvrez chaque outil dans l'ordre recommandé pour une démo fluide et professionnelle."
      />

      <SoutenanceLayout
        sidebar={
          <StepperSidebar
            steps={steps}
            profile={profile}
            activeStepId={activeStep?.id ?? ""}
            onSelect={setActiveStepId}
            getHealth={getHealth}
          />
        }
      >
        <div className="glass-panel p-6 sm:p-8">
          <p className="eyebrow mb-2">Étape active</p>
          <h2 className="font-display text-2xl font-bold text-white">{activeStep?.title}</h2>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-400">
            {activeStep?.description}
          </p>

          {activeTool ? (
            <div className="mt-8 space-y-6">
              <ToolCard
                tool={activeTool}
                healthStatus={getHealth(activeTool)}
                latencyMs={getLatency(activeTool)}
                className="max-w-2xl !shadow-none"
              />
              <a
                href={activeTool.url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary-gold"
              >
                Lancer — {activeTool.name}
              </a>
            </div>
          ) : (
            <p className="mt-6 text-sm text-slate-500">
              Sélectionnez une étape dans le parcours pour afficher l&apos;outil associé.
            </p>
          )}
        </div>

        <section className="mt-10">
          <p className="eyebrow mb-4">Vue d&apos;ensemble</p>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            {criticalTools.map((tool) => (
              <ToolCard
                key={tool.id}
                tool={tool}
                healthStatus={getHealth(tool)}
                latencyMs={getLatency(tool)}
              />
            ))}
          </div>
        </section>
      </SoutenanceLayout>
    </div>
  );
}

interface StepperSidebarProps {
  steps: SoutenanceStep[];
  profile: StackProfile;
  activeStepId: string;
  onSelect: (id: string) => void;
  getHealth: (tool: ToolDefinition) => HealthStatus;
}

function StepperSidebar({
  steps,
  profile,
  activeStepId,
  onSelect,
  getHealth,
}: StepperSidebarProps) {
  return (
    <ol className="space-y-1">
      {steps.map((step, index) => {
        const tool = step.toolId
          ? resolveSoutenanceTool(step, profile)
          : null;
        const isActive = step.id === activeStepId;
        const health = tool ? getHealth(tool) : undefined;
        const isLast = index === steps.length - 1;

        return (
          <li key={step.id} className="relative">
            {!isLast ? (
              <span
                className="absolute left-[1.125rem] top-10 bottom-0 w-px bg-white/[0.08]"
                aria-hidden
              />
            ) : null}
            <button
              type="button"
              onClick={() => onSelect(step.id)}
              className={`relative flex w-full items-start gap-3 rounded-xl px-2 py-3 text-left transition-all ${
                isActive
                  ? "bg-gold/10 ring-1 ring-gold/30"
                  : "hover:bg-white/[0.04]"
              }`}
            >
              <span
                className={`relative z-10 flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  isActive
                    ? "bg-gold text-navy-deep"
                    : "border border-white/10 bg-navy-deep text-slate-400"
                }`}
              >
                {index + 1}
              </span>
              <div className="min-w-0 flex-1 pt-0.5">
                <p
                  className={`text-sm font-semibold ${
                    isActive ? "text-gold-light" : "text-white"
                  }`}
                >
                  {step.title}
                </p>
                <p className="mt-0.5 line-clamp-2 text-2xs text-slate-500">
                  {step.description}
                </p>
                {health ? (
                  <div className="mt-2">
                    <ServiceStatusBadge status={health} compact />
                  </div>
                ) : null}
              </div>
            </button>
          </li>
        );
      })}
    </ol>
  );
}

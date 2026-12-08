import { ToolCard } from "../components/ToolCard";
import { PageHero } from "../components/PageHero";
import { SectionHeader } from "../components/SectionHeader";
import { getToolsByCategory, type ToolCategory } from "../config/toolRegistry";
import { usePortal } from "../context/PortalContext";

interface CategoryPageProps {
  eyebrow: string;
  title: string;
  description: string;
  category: ToolCategory;
}

function CategoryPage({ eyebrow, title, description, category }: CategoryPageProps) {
  const { profile, getHealth, getLatency } = usePortal();
  const tools = getToolsByCategory(profile, category);

  return (
    <div className="animate-fade-up">
      <PageHero eyebrow={eyebrow} title={title} description={description} />

      {tools.length === 0 ? (
        <div className="glass-panel p-8 text-center text-sm text-slate-400">
          Aucun service pour ce profil. Modifiez l&apos;environnement sur la page Accueil.
        </div>
      ) : (
        <>
          <SectionHeader
            title={`${tools.length} services`}
            description="Cliquez sur Accéder pour ouvrir l'outil dans un nouvel onglet."
          />
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {tools.map((tool) => (
              <ToolCard
                key={tool.id}
                tool={tool}
                healthStatus={getHealth(tool)}
                latencyMs={getLatency(tool)}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export function MonitoringPage() {
  return (
    <CategoryPage
      eyebrow="Observabilité"
      title="Monitoring & Métriques"
      description="Grafana, Prometheus et tableaux de bord opérationnels pour le suivi en temps réel de l'infrastructure campus."
      category="monitoring"
    />
  );
}

export function MlApisPage() {
  return (
    <CategoryPage
      eyebrow="Intelligence artificielle"
      title="ML & APIs"
      description="MLflow, FastAPI et services d'inférence — registry modèles, documentation API et pipelines ML."
      category="ml-apis"
    />
  );
}

export function IotStreamPage() {
  return (
    <CategoryPage
      eyebrow="Infrastructure temps réel"
      title="IoT & Streaming"
      description="MQTT, Kafka, Spark, HorizonX et feature store — pipeline IoT campus de bout en bout."
      category="iot-stream"
    />
  );
}

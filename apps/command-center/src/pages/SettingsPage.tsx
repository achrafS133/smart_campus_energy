import { PageHero } from "../components/PageHero";
import { StackProfileSwitcher } from "../components/StackProfileSwitcher";
import { PROFILE_LABELS, toolRegistry } from "../config/toolRegistry";
import { usePortal } from "../context/PortalContext";

export function SettingsPage() {
  const { profile, setProfile } = usePortal();

  return (
    <div className="animate-fade-up space-y-8">
      <PageHero
        eyebrow="Administration"
        title="Paramètres & configuration"
        description="Gérez le profil de stack, consultez les conflits de ports et la configuration du chatbot."
      />

      <StackProfileSwitcher profile={profile} onChange={setProfile} />

      <div className="grid gap-5 md:grid-cols-2">
        <section className="glass-panel p-6">
          <p className="eyebrow mb-2">Actif</p>
          <h3 className="font-display text-lg font-semibold text-white">Profil courant</h3>
          <p className="mt-3 text-2xl font-bold text-gold-light">{PROFILE_LABELS[profile]}</p>
        </section>

        <section className="glass-panel p-6">
          <p className="eyebrow mb-2">Chatbot</p>
          <h3 className="font-display text-lg font-semibold text-white">Campus Energy Advisor</h3>
          <p className="mt-3 font-mono text-sm text-slate-400">{toolRegistry.chatbotUrl}</p>
          <p className="mt-2 text-2xs text-slate-500">
            Fallback ports : {toolRegistry.chatbotFallbackPorts.join(", ")}
          </p>
        </section>
      </div>

      <section className="glass-panel p-6">
        <p className="eyebrow mb-2">Infrastructure</p>
        <h3 className="font-display text-lg font-semibold text-white">Conflits de ports</h3>
        <div className="mt-4 divide-y divide-white/[0.06]">
          {toolRegistry.portConflicts.map((conflict) => (
            <div key={conflict.port} className="flex gap-4 py-3 text-sm">
              <span className="w-16 shrink-0 font-mono font-semibold text-gold">
                :{conflict.port}
              </span>
              <span className="text-slate-400">{conflict.services.join(" · ")}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

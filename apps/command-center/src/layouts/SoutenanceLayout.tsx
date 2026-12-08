import type { ReactNode } from "react";

interface SoutenanceLayoutProps {
  sidebar: ReactNode;
  children: ReactNode;
}

export function SoutenanceLayout({ sidebar, children }: SoutenanceLayoutProps) {
  return (
    <div className="grid grid-cols-1 gap-8 lg:grid-cols-[300px_1fr] xl:grid-cols-[340px_1fr]">
      <aside className="glass-panel h-fit p-4 lg:sticky lg:top-28">
        <p className="eyebrow mb-4 px-2">Parcours démo</p>
        {sidebar}
      </aside>
      <section>{children}</section>
    </div>
  );
}

import type { ReactNode } from "react";

/** Bloc objectif PFE — remplace l’ancien bouton « Mode soutenance » */
export function ProjectObjectiveHero({ children }: { children?: ReactNode }) {
  return (
    <div className="max-w-md border-l-2 border-gold/50 pl-5">
      {children}
    </div>
  );
}

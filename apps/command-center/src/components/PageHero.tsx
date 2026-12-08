import type { ReactNode } from "react";
import { CampusNetworkVisual } from "./CampusNetworkVisual";

interface PageHeroProps {
  eyebrow: string;
  title: string;
  highlight?: string;
  description: string;
  children?: ReactNode;
  visual?: boolean;
}

export function PageHero({
  eyebrow,
  title,
  highlight,
  description,
  children,
  visual = true,
}: PageHeroProps) {
  return (
    <section className="relative -mx-4 mb-12 overflow-hidden rounded-3xl border border-white/[0.08] bg-mesh-hero shadow-glow-blue sm:-mx-6 lg:-mx-8">
      <div className="pointer-events-none absolute inset-0 bg-grid-subtle bg-grid opacity-30" aria-hidden />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-navy-deep/80 via-transparent to-navy-deep/60" />

      {/* Corner accents */}
      <div className="pointer-events-none absolute left-0 top-0 h-32 w-32 bg-gradient-to-br from-gold/10 to-transparent" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-40 w-40 bg-gradient-to-tl from-brand/10 to-transparent" />

      <div className="relative grid items-center gap-8 px-6 py-12 sm:px-10 lg:grid-cols-2 lg:gap-12 lg:px-14 lg:py-16">
        <div>
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-gold/25 bg-gold/10 px-4 py-1.5">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-gold" />
            <p className="eyebrow !tracking-[0.18em]">{eyebrow}</p>
          </div>

          <h1 className="page-title">
            {title}
            {highlight ? (
              <>
                <br />
                <span className="gradient-text">{highlight}</span>
              </>
            ) : null}
          </h1>

          <p className="mt-5 max-w-lg text-base leading-relaxed text-slate-300 sm:text-lg">
            {description}
          </p>

          {children ? <div className="mt-8 flex flex-wrap gap-3">{children}</div> : null}
        </div>

        {visual ? (
          <div className="hidden lg:block">
            <CampusNetworkVisual />
          </div>
        ) : null}
      </div>

      <div className="accent-line" />
    </section>
  );
}

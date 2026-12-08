import type { ReactNode } from "react";
import { HERO_IMAGE } from "../../config/homeEditorial";

interface CinematicHeroProps {
  eyebrow: string;
  title: string;
  highlight: string;
  description: string;
  children?: ReactNode;
}

export function CinematicHero({
  eyebrow,
  title,
  highlight,
  description,
  children,
}: CinematicHeroProps) {
  return (
    <section className="cinematic-hero relative -mx-4 flex min-h-[92vh] flex-col justify-end overflow-hidden sm:-mx-6 lg:-mx-8">
      <div className="absolute inset-0">
        <img
          src={HERO_IMAGE.url}
          alt={HERO_IMAGE.alt}
          className="h-full w-full scale-105 object-cover object-center opacity-40"
          loading="eager"
          decoding="async"
        />
        <div className="absolute inset-0 bg-[#050E1C]/70" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#050E1C] via-[#050E1C]/55 to-[#050E1C]/25" />
        <div className="absolute inset-0 bg-gradient-to-r from-[#050E1C] via-transparent to-transparent" />
      </div>

      <div className="relative w-full border-b border-white/[0.08] px-6 pb-16 pt-32 sm:px-10 lg:px-14 lg:pb-24">
        <div className="max-w-5xl">
          <p className="editorial-eyebrow">{eyebrow}</p>

          <h1 className="mt-8 font-display text-[clamp(2.5rem,6vw,4.75rem)] font-bold uppercase leading-[0.95] tracking-[-0.03em] text-white">
            {title}
            <span className="mt-3 block font-extrabold text-white/90">{highlight}</span>
          </h1>

          <p className="mt-8 max-w-xl text-base font-light leading-relaxed text-slate-400 md:text-lg">
            {description}
          </p>

          {children ? (
            <div className="mt-12 flex flex-wrap items-center gap-6">{children}</div>
          ) : null}
        </div>
      </div>

      <a
        href="#stack"
        className="editorial-scroll-hint absolute bottom-8 left-1/2 hidden -translate-x-1/2 flex-col items-center gap-2 text-slate-500 transition-colors hover:text-white lg:flex"
        aria-label="Défiler vers le contenu"
      >
        <span className="text-[10px] font-medium uppercase tracking-[0.35em]">Scroll</span>
        <span className="block h-10 w-px bg-gradient-to-b from-gold/80 to-transparent" />
      </a>
    </section>
  );
}

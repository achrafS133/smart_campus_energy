import type { ReactNode } from "react"
import { HERO_IMAGE } from "@/lib/home-editorial"

export function CinematicHero({
  eyebrow,
  title,
  highlight,
  description,
  children,
}: {
  eyebrow: string
  title: string
  highlight: string
  description: string
  children?: ReactNode
}) {
  return (
    <section className="relative flex min-h-[92vh] flex-col justify-end overflow-hidden border-b border-border/60">
      <div className="absolute inset-0">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={HERO_IMAGE.url}
          alt={HERO_IMAGE.alt}
          className="h-full w-full scale-105 object-cover opacity-40"
          loading="eager"
          decoding="async"
        />
        <div className="absolute inset-0 bg-navy/70" />
        <div className="absolute inset-0 bg-gradient-to-t from-navy via-navy/55 to-navy/25" />
        <div className="absolute inset-0 bg-gradient-to-r from-navy via-transparent to-transparent" />
      </div>

      <div className="relative w-full px-4 pb-16 pt-32 sm:px-6 lg:px-8 lg:pb-24">
        <div className="mx-auto max-w-5xl">
          <p className="text-[10px] font-semibold uppercase tracking-[0.32em] text-gold-bright">{eyebrow}</p>
          <h1 className="mt-8 font-display text-[clamp(2.5rem,6vw,4.75rem)] font-bold uppercase leading-[0.95] tracking-[-0.03em] text-foreground">
            {title}
            <span className="mt-3 block font-extrabold text-foreground/90">{highlight}</span>
          </h1>
          <p className="mt-8 max-w-xl text-base font-light leading-relaxed text-muted-foreground md:text-lg">
            {description}
          </p>
          {children ? <div className="mt-12 flex flex-wrap items-center gap-6">{children}</div> : null}
        </div>
      </div>

      <a
        href="#stack"
        className="absolute bottom-8 left-1/2 hidden -translate-x-1/2 flex-col items-center gap-2 text-muted-foreground transition-colors hover:text-foreground lg:flex"
        aria-label="Défiler vers le contenu"
      >
        <span className="text-[10px] font-medium uppercase tracking-[0.35em]">Scroll</span>
        <span className="block h-10 w-px bg-gradient-to-b from-gold/80 to-transparent" />
      </a>
    </section>
  )
}

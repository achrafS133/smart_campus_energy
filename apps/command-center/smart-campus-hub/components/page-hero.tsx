export function PageHero({
  eyebrow,
  title,
  description,
  children,
}: {
  eyebrow: string
  title: string
  description: string
  children?: React.ReactNode
}) {
  return (
    <div className="relative overflow-hidden border-b border-border/40">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 opacity-30"
        style={{
          background: "radial-gradient(ellipse 60% 80% at 100% 0%, rgba(201,162,39,0.1), transparent)",
        }}
      />
      <div className="relative mx-auto max-w-7xl px-4 py-14 sm:px-6 md:py-18">
        <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-gold/30 bg-gold/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.2em] text-gold-bright">
          {eyebrow}
        </p>
        <h1 className="max-w-3xl text-balance font-display text-3xl font-extrabold tracking-tight text-foreground md:text-4xl lg:text-5xl">
          {title}
        </h1>
        <p className="mt-4 max-w-2xl text-pretty text-base leading-relaxed text-muted-foreground md:text-lg">
          {description}
        </p>
        {children && <div className="mt-8">{children}</div>}
      </div>
      <div className="h-px bg-gradient-to-r from-transparent via-gold/35 to-transparent" />
    </div>
  )
}

export function AmbientBackground() {
  return (
    <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden" aria-hidden>
      <div className="orb -left-32 -top-32 h-96 w-96 animate-float bg-brand/10" />
      <div className="orb -right-20 top-1/4 h-80 w-80 animate-float-delayed bg-gold/8" />
      <div className="orb bottom-0 left-1/3 h-72 w-72 animate-float bg-accent-violet/6" />
      <div
        className="absolute inset-0 bg-grid-subtle bg-grid opacity-[0.15]"
        style={{ maskImage: "radial-gradient(ellipse at center, black 20%, transparent 75%)" }}
      />
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-navy-deep/50 to-navy-deep" />
    </div>
  );
}

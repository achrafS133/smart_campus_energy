export function Background() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(900px 550px at 85% -8%, rgba(1,118,211,0.14), transparent 55%), radial-gradient(700px 450px at 8% 20%, rgba(201,162,39,0.09), transparent 50%), radial-gradient(500px 400px at 50% 100%, rgba(1,118,211,0.06), transparent 60%), linear-gradient(180deg, #050e1c 0%, #071525 50%, #050e1c 100%)",
        }}
      />
      <div className="grid-overlay absolute inset-0 opacity-60" />
      <div
        className="absolute -left-24 top-16 h-96 w-96 rounded-full blur-3xl opacity-25"
        style={{
          background: "radial-gradient(circle, rgba(201,162,39,0.35), transparent 70%)",
          animation: "orb-float 16s ease-in-out infinite",
        }}
      />
      <div
        className="absolute right-[-6rem] top-1/4 h-[28rem] w-[28rem] rounded-full blur-3xl opacity-20"
        style={{
          background: "radial-gradient(circle, rgba(1,118,211,0.35), transparent 70%)",
          animation: "orb-float 22s ease-in-out infinite reverse",
        }}
      />
      <div
        className="absolute bottom-[-8rem] left-1/3 h-80 w-80 rounded-full blur-3xl opacity-15"
        style={{
          background: "radial-gradient(circle, rgba(34,211,238,0.25), transparent 70%)",
          animation: "orb-float 18s ease-in-out infinite",
        }}
      />
    </div>
  )
}

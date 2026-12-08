import { useCallback, useEffect, useState } from "react";

/** Placeholder — replace with real support line in production */
export const SUPPORT_PHONE = "+212600000000";
export const SUPPORT_PHONE_DISPLAY = "+212 600 000 000";

function MessageSquareIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  );
}

function PhoneIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
    </svg>
  );
}

function CloseIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      aria-hidden
    >
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}

export function SupportWidget() {
  const [open, setOpen] = useState(false);

  const openChatbot = useCallback(() => {
    window.open("http://localhost:8091/", "_blank", "noopener,noreferrer");
    setOpen(false);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <div className="fixed bottom-6 right-6 z-[60] flex flex-col items-end gap-3">
      {open ? (
        <div
          className="flex w-[min(100vw-3rem,17rem)] animate-in flex-col gap-2 duration-300 slide-in-from-bottom-5"
          role="menu"
          aria-label="Support rapide"
        >
          <button
            type="button"
            role="menuitem"
            onClick={openChatbot}
            className="group flex items-center gap-3 rounded-xl border border-white/10 bg-slate-800/90 px-4 py-3 text-left shadow-lg backdrop-blur-md transition-all duration-200 hover:border-gold/40 hover:bg-slate-800 hover:shadow-glow"
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-lg ring-1 ring-cyan-400/40">
              <img
                src="/images/editorial/aida-avatar.png?v=2"
                alt=""
                className="h-full w-full object-cover"
                aria-hidden
              />
            </span>
            <span>
              <span className="block text-sm font-semibold text-white">AIDA</span>
              <span className="block text-[11px] text-slate-400">AI Data Advisor · nouvel onglet</span>
            </span>
          </button>

          <a
            href={`tel:${SUPPORT_PHONE}`}
            role="menuitem"
            className="group flex items-center gap-3 rounded-xl border border-white/10 bg-slate-800/90 px-4 py-3 text-left shadow-lg backdrop-blur-md transition-all duration-200 hover:border-gold/40 hover:bg-slate-800 hover:shadow-glow"
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gold/15 text-gold-light ring-1 ring-gold/25 transition-colors group-hover:bg-gold/25">
              <PhoneIcon className="h-4 w-4" />
            </span>
            <span>
              <span className="block text-sm font-semibold text-white">
                Contacter le Support
              </span>
              <span className="block text-[11px] text-slate-400">{SUPPORT_PHONE_DISPLAY}</span>
            </span>
          </a>
        </div>
      ) : null}

      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label={open ? "Fermer le menu support" : "Ouvrir le menu support"}
        className={`relative flex h-14 w-14 items-center justify-center overflow-hidden rounded-full border-2 border-cyan-400/50 bg-[#032D60] shadow-[0_0_20px_rgba(34,211,238,0.35)] transition-all duration-300 hover:scale-105 hover:shadow-[0_0_28px_rgba(34,211,238,0.45)] active:scale-95 ${
          open ? "rotate-0" : ""
        }`}
      >
        <span
          className={`absolute transition-all duration-300 ${open ? "rotate-90 scale-100 opacity-100" : "rotate-0 scale-0 opacity-0"}`}
        >
          <CloseIcon className="h-6 w-6 text-cyan-100" />
        </span>
        <span
          className={`absolute transition-all duration-300 ${open ? "rotate-90 scale-0 opacity-0" : "rotate-0 scale-100 opacity-100"}`}
        >
          <img src="/images/editorial/aida-avatar.png?v=2" alt="AIDA" className="h-full w-full object-cover" />
        </span>

        {!open ? (
          <span className="absolute right-1 top-1 flex h-3 w-3">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
            <span className="relative inline-flex h-3 w-3 rounded-full border-2 border-navy-deep bg-emerald-400" />
          </span>
        ) : null}
      </button>
    </div>
  );
}

import { useState } from "react";

type GradientSide = "bottom" | "left" | "right";

interface EditorialImagePanelProps {
  src: string;
  alt: string;
  gradient?: GradientSide;
  className?: string;
  priority?: boolean;
  fullBleed?: boolean;
  bleedEdge?: "left" | "right";
}

const GRADIENT_CLASS: Record<GradientSide, string> = {
  bottom: "bg-gradient-to-t from-[#050E1C] via-[#050E1C]/50 to-transparent",
  left: "bg-gradient-to-r from-[#050E1C] via-[#050E1C]/45 to-transparent",
  right: "bg-gradient-to-l from-[#050E1C] via-[#050E1C]/45 to-transparent",
};

export function EditorialImagePanel({
  src,
  alt,
  gradient = "bottom",
  className = "",
  priority = false,
  fullBleed = false,
  bleedEdge = "right",
}: EditorialImagePanelProps) {
  const [failed, setFailed] = useState(false);

  return (
    <div
      className={`editorial-image-panel group relative h-full min-h-[340px] overflow-hidden bg-[#050E1C] lg:min-h-full ${
        fullBleed
          ? bleedEdge === "right"
            ? "lg:rounded-none"
            : "lg:rounded-none"
          : "rounded-sm border border-white/[0.06]"
      } ${className}`}
    >
      {!failed ? (
        <img
          src={src}
          alt={alt}
          loading={priority ? "eager" : "lazy"}
          decoding="async"
          onError={() => setFailed(true)}
          className="absolute inset-0 h-full w-full object-cover transition-transform duration-[1.2s] ease-out group-hover:scale-[1.04]"
        />
      ) : (
        <div className="absolute inset-0 flex items-end p-6">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{alt}</p>
        </div>
      )}

      <div
        className={`pointer-events-none absolute inset-0 ${GRADIENT_CLASS[gradient]}`}
        aria-hidden
      />
      <div
        className="pointer-events-none absolute inset-0 bg-black/20 transition-opacity duration-700 group-hover:opacity-0"
        aria-hidden
      />

      <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-white/[0.08]" />
      <div className="pointer-events-none absolute inset-y-0 left-0 w-px bg-white/[0.04]" />
    </div>
  );
}

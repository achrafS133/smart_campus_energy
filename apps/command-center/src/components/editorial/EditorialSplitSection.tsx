import type { ReactNode } from "react";
import { EditorialImagePanel } from "./EditorialImagePanel";

interface EditorialSplitSectionProps {
  index?: string;
  eyebrow: string;
  title: string;
  headline: string;
  description: string;
  stackPoints: string[];
  imageUrl: string;
  imageAlt: string;
  imagePosition?: "left" | "right";
  gradient?: "bottom" | "left" | "right";
  children?: ReactNode;
  featured?: boolean;
  className?: string;
  id?: string;
}

export function EditorialSplitSection({
  index,
  eyebrow,
  title,
  headline,
  description,
  stackPoints,
  imageUrl,
  imageAlt,
  imagePosition = "right",
  gradient = "bottom",
  children,
  featured = false,
  className = "",
  id,
}: EditorialSplitSectionProps) {
  const textBlock = (
    <div
      className={`flex flex-col justify-center px-6 py-16 sm:px-10 lg:px-14 lg:py-24 ${
        featured ? "border-l border-gold/30" : ""
      }`}
    >
      <div className="mx-auto w-full max-w-lg lg:mx-0">
        <div className="flex items-center gap-4">
          {index ? (
            <span className="editorial-index" aria-hidden>
              {index}
            </span>
          ) : null}
          <span className="editorial-eyebrow">{eyebrow}</span>
        </div>

        <p className="mt-6 text-xs font-medium uppercase tracking-[0.2em] text-slate-600">
          {title}
        </p>

        <h2 className="editorial-headline mt-4">{headline}</h2>

        <p className="mt-6 text-base font-light leading-relaxed text-slate-400">
          {description}
        </p>

        <div className="editorial-spec-grid mt-10">
          {stackPoints.map((point) => (
            <span key={point} className="editorial-spec-item">
              {point}
            </span>
          ))}
        </div>

        {children}
      </div>
    </div>
  );

  const imageBlock = (
    <EditorialImagePanel
      src={imageUrl}
      alt={imageAlt}
      gradient={gradient}
      fullBleed
      bleedEdge={imagePosition === "left" ? "left" : "right"}
    />
  );

  return (
    <section
      id={id}
      className={`editorial-section-full editorial-reveal scroll-mt-28 -mx-4 border-t border-white/[0.06] sm:-mx-6 lg:-mx-8 ${className}`}
    >
      <div className="grid min-h-[min(88vh,780px)] lg:grid-cols-2">
        {imagePosition === "left" ? (
          <>
            {imageBlock}
            {textBlock}
          </>
        ) : (
          <>
            {textBlock}
            {imageBlock}
          </>
        )}
      </div>
    </section>
  );
}

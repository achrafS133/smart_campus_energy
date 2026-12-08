"use client"

import type { ReactNode } from "react"
import { EditorialImagePanel } from "@/components/editorial/editorial-image-panel"
import { cn } from "@/lib/utils"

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
  className,
  id,
}: {
  index?: string
  eyebrow: string
  title: string
  headline: string
  description: string
  stackPoints: string[]
  imageUrl: string
  imageAlt: string
  imagePosition?: "left" | "right"
  gradient?: "bottom" | "left" | "right"
  children?: ReactNode
  featured?: boolean
  className?: string
  id?: string
}) {
  const textBlock = (
    <div
      className={cn(
        "flex flex-col justify-center px-4 py-16 sm:px-6 lg:px-8 lg:py-24",
        featured && "border-l border-gold/30",
      )}
    >
      <div className="mx-auto w-full max-w-lg lg:mx-0">
        <div className="flex items-center gap-4">
          {index ? (
            <span className="font-mono text-sm font-light tabular-nums text-muted-foreground" aria-hidden>
              {index}
            </span>
          ) : null}
          <span className="text-[10px] font-semibold uppercase tracking-[0.32em] text-gold-bright">{eyebrow}</span>
        </div>
        <p className="mt-6 text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">{title}</p>
        <h2 className="mt-4 font-display text-[clamp(1.75rem,4vw,3.25rem)] font-bold uppercase leading-[1.02] tracking-[-0.02em] text-foreground">
          {headline}
        </h2>
        <p className="mt-6 text-base font-light leading-relaxed text-muted-foreground">{description}</p>
        <div className="mt-10 flex flex-wrap gap-x-6 gap-y-3 border-t border-border/60 pt-8">
          {stackPoints.map((point) => (
            <span key={point} className="text-[11px] font-medium uppercase tracking-[0.18em] text-muted-foreground">
              {point}
            </span>
          ))}
        </div>
        {children}
      </div>
    </div>
  )

  const imageBlock = <EditorialImagePanel src={imageUrl} alt={imageAlt} gradient={gradient} />

  return (
    <section
      id={id}
      className={cn("border-t border-border/60 bg-navy editorial-reveal scroll-mt-28", className)}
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
  )
}

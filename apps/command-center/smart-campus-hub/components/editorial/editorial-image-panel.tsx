"use client"

import { useState } from "react"
import { cn } from "@/lib/utils"

type GradientSide = "bottom" | "left" | "right"

const GRADIENT_CLASS: Record<GradientSide, string> = {
  bottom: "bg-gradient-to-t from-navy via-navy/50 to-transparent",
  left: "bg-gradient-to-r from-navy via-navy/45 to-transparent",
  right: "bg-gradient-to-l from-navy via-navy/45 to-transparent",
}

export function EditorialImagePanel({
  src,
  alt,
  gradient = "bottom",
  className,
  priority = false,
}: {
  src: string
  alt: string
  gradient?: GradientSide
  className?: string
  priority?: boolean
}) {
  const [failed, setFailed] = useState(false)

  return (
    <div
      className={cn(
        "group relative h-full min-h-[340px] overflow-hidden bg-navy lg:min-h-full",
        className,
      )}
    >
      {!failed ? (
        // eslint-disable-next-line @next/next/no-img-element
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
          <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">{alt}</p>
        </div>
      )}
      <div className={cn("pointer-events-none absolute inset-0", GRADIENT_CLASS[gradient])} />
      <div className="pointer-events-none absolute inset-0 bg-black/20 transition-opacity duration-700 group-hover:opacity-0" />
      <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-white/[0.08]" />
    </div>
  )
}

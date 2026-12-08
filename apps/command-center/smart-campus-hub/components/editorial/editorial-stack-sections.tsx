"use client"

import { EditorialSplitSection } from "@/components/editorial/editorial-split-section"
import { EditorialToolList } from "@/components/editorial/editorial-tool-list"
import { CATEGORY_EDITORIAL, SECTION_ORDER } from "@/lib/home-editorial"
import { useProfile } from "@/hooks/use-profile"
import { getToolsByCategory } from "@/lib/registry"

export function EditorialStackSections() {
  const { profile } = useProfile()

  const active = SECTION_ORDER.filter(
    (key) => getToolsByCategory(key, profile).length > 0,
  )

  return (
    <>
      {active.map((key, index) => {
        const editorial = CATEGORY_EDITORIAL[key]
        const sectionIndex = String(index + 3).padStart(2, "0")
        return (
          <EditorialSplitSection
            key={key}
            index={sectionIndex}
            eyebrow={editorial.eyebrow}
            title={editorial.title}
            headline={editorial.headline}
            description={editorial.description}
            stackPoints={editorial.stackPoints}
            imageUrl={editorial.imageUrl}
            imageAlt={editorial.imageAlt}
            imagePosition={index % 2 === 0 ? "right" : "left"}
            gradient={editorial.gradient}
          >
            <EditorialToolList category={key} />
          </EditorialSplitSection>
        )
      })}
    </>
  )
}

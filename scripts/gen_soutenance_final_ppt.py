#!/usr/bin/env python3
"""Generate deliverables/presentation/build_presentation_soutenance_final.py from v2 base."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "deliverables" / "presentation" / "build_presentation_um6p_v2.py"
DST = ROOT / "deliverables" / "presentation" / "build_presentation_soutenance_final.py"

REPLACEMENTS: list[tuple[str, str]] = []

NEW_DOCSTRING = '''"""Build soutenance finale — legacy UM6P style + notebook viz + screenshots v2.

Preserves visual DNA from Presentation_PFE_Energie_backup.pptx:
  - UM6P orange (#C84C31), Quattrocento Sans, 13.333x7.5 in
  - Title / MERCI slides (orange fill + white header bar + logos)
  - Section dividers (orange left panel + large numeral)
  - Content slides: navbar, heading underline, footer, bullet cards

Outputs:
  - Presentation_PFE_Energie.pptx
  - Presentation_PFE_Energie_COMPLETE.pptx
"""'''

BULLET = "\u2022 "
CHAMPION = "LightGBM (champion)"


def main() -> None:
    text = SRC.read_text(encoding="utf-8-sig")
    # Replace module docstring only (keep coding line + future import order)
    text = re.sub(
        r'^# -\*- coding: utf-8 -\*-\s*\n"""[\s\S]*?"""',
        f"# -*- coding: utf-8 -*-\n{NEW_DOCSTRING}",
        text,
        count=1,
    )

    for old, new in REPLACEMENTS:
        if old in text:
            text = text.replace(old, new)

    # Footer legacy backup style
    text = text.replace(
        '"CAMPUS Ω - Jumeau numérique UM6P  ·  UMI | UM6P"',
        '"Plateforme d\'Analyse Énergétique  ·  UMI | UM6P"',
    )

    # Bullets: use Unicode bullet via escape in generated source
    text = re.sub(
        r'\["[^"]*" \+ it for it in items\]',
        f'["{BULLET}" + it for it in items]',
        text,
    )

    # LightGBM champion row (avoid special star char issues on Windows)
    text = re.sub(
        r'\("LightGBM[^"]*", "2,07 %"',
        f'("{CHAMPION}", "2,07 %"',
        text,
    )

    DST.write_text(text, encoding="utf-8")
    print(f"Generated {DST} ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()

"""Count spoken words in soutenance-script.md."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/soutenance-script.md")
text = path.read_text(encoding="utf-8")

# Spoken blocks: between slide headers (--- Slide N:) after **Durée:**
blocks = []
slide_sections = re.split(r"(?=--- Slide \d+)", text)
for section in slide_sections:
    if "**Durée :" not in section:
        continue
    m = re.search(r"\*\*Durée :\*\*[^\n]*\n\n(.+)", section, re.DOTALL)
    if not m:
        continue
    block = m.group(1).strip()
    block = re.split(r"\n---\n", block)[0].strip()
    if block and not block.startswith("|"):
        blocks.append(block)

spoken = " ".join(blocks)
words = re.findall(r"[\w']+", spoken, re.UNICODE)
print(f"Slides: {len(blocks)}")
print(f"Words: {len(words)}")
print(f"130 wpm: {len(words)/130:.1f} min")
print(f"140 wpm: {len(words)/140:.1f} min")

# Per-phase counts (slides 1-5, 6-9, 10-16, 17-27, 28-32)
phases = [(1, 5), (6, 9), (10, 16), (17, 27), (28, 32)]
phase_names = [
    "Introduction & contexte",
    "Problématique & architecture",
    "Technologies & modèles",
    "Implémentation & démonstration",
    "Défis, transparence & clôture",
]
print("\nPer phase:")
for (lo, hi), name in zip(phases, phase_names):
    phase_blocks = blocks[lo - 1 : hi]
    pw = len(re.findall(r"[\w']+", " ".join(phase_blocks), re.UNICODE))
    print(f"  {name} ({lo}-{hi}): {pw} words, {pw/130:.1f}-{pw/140:.1f} min")

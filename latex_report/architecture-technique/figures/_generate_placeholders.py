"""Génère les gabarits d'images du chapitre « Architecture technique ».

Chaque fichier produit est une image neutre portant son propre nom : il suffit
de l'écraser par le schéma ou la capture définitive, sans modifier main.tex.

    python figures/_generate_placeholders.py

Les fichiers déjà remplacés (taille supérieure au gabarit) ne sont pas écrasés,
sauf si l'option --force est passée.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent

# nom de fichier -> (largeur, hauteur, intitulé affiché)
FIGURES: dict[str, tuple[int, int, str]] = {
    "architecture_globale.png": (1800, 900, "Architecture globale de la plateforme"),
    "eda_profils_temporels.png": (1600, 800, "EDA — profils temporels de la charge"),
    "eda_correlations.png": (1200, 1000, "EDA — matrice de correlation"),
    "pipeline_pretraitement.png": (1800, 640, "Chaine de pretraitement"),
    "comparaison_modeles.png": (1600, 900, "Comparaison des huit modeles"),
    "predictions_vs_reel.png": (1800, 760, "Previsions vs observations"),
    "mlflow_experiences.png": (1800, 900, "MLflow — suivi des experiences"),
    "dvc_versionnement.png": (1500, 800, "DVC — versionnement des donnees"),
    "stack_docker.png": (1800, 820, "Pile de conteneurs Docker"),
    "agent_brain_architecture.png": (1800, 900, "Agent Brain — graphe d'orchestration"),
    "rag_pipeline.png": (1800, 640, "Chaine de recherche augmentee (RAG)"),
    "dashboard_powerbi.png": (1800, 1010, "Power BI — page de synthese"),
    "application_streamlit.png": (1600, 900, "Streamlit — exploration interactive"),
    "supervision_technique.png": (1800, 860, "Supervision technique"),
}

BG = (243, 246, 250)
BORDER = (150, 168, 190)
TITLE = (16, 58, 94)
SUB = (110, 124, 140)


def _font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _centered(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill, width: int) -> None:
    x0, _, x1, _ = draw.textbbox((0, 0), text, font=font)
    draw.text(((width - (x1 - x0)) / 2, y), text, font=font, fill=fill)


def build(name: str, width: int, height: int, label: str) -> None:
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    dash, inset = 26, 14
    for x in range(inset, width - inset, dash * 2):
        draw.line([(x, inset), (min(x + dash, width - inset), inset)], fill=BORDER, width=4)
        draw.line(
            [(x, height - inset), (min(x + dash, width - inset), height - inset)],
            fill=BORDER,
            width=4,
        )
    for y in range(inset, height - inset, dash * 2):
        draw.line([(inset, y), (inset, min(y + dash, height - inset))], fill=BORDER, width=4)
        draw.line(
            [(width - inset, y), (width - inset, min(y + dash, height - inset))],
            fill=BORDER,
            width=4,
        )

    big, small, mono = _font(int(height * 0.062)), _font(int(height * 0.036)), _font(
        int(height * 0.032)
    )
    _centered(draw, int(height * 0.40), label, big, TITLE, width)
    _centered(draw, int(height * 0.50), "gabarit — remplacer par le visuel definitif", small, SUB, width)
    _centered(draw, int(height * 0.57), f"figures/{name}", mono, SUB, width)

    img.save(HERE / name)


def main() -> int:
    force = "--force" in sys.argv
    created, kept = 0, 0
    for name, (w, h, label) in FIGURES.items():
        target = HERE / name
        if target.exists() and not force:
            kept += 1
            continue
        build(name, w, h, label)
        created += 1
    print(f"{created} gabarit(s) genere(s), {kept} fichier(s) conserve(s) dans {HERE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Genere les gabarits PNG + copie les captures reelles depuis pfe-template."""
from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT.parent / "pfe-template" / "figures"

PLACEHOLDERS = {
    "01_organigramme.png": (1600, 720, "Organigramme UM6P"),
    "02_scrum_cycle.png": (1400, 680, "Cycle Scrum"),
    "03_gantt_pfe.png": (1800, 520, "Gantt Avril-Septembre"),
    "04_data_lifecycle.png": (1700, 780, "Data Engineering Lifecycle"),
    "05_medallion.png": (1500, 620, "Medallion B/S/G"),
    "06_lambda_kappa.png": (1600, 700, "Lambda vs Kappa"),
    "07_etl_elt.png": (1500, 640, "ETL vs ELT"),
    "08_gouvernance.png": (1600, 820, "Gouvernance donnees"),
    "09_ia_hierarchie.png": (1300, 760, "Hierarchie IA/ML/DL"),
    "10_stack_outils.png": (1700, 1100, "Stack outils 28 logos"),
    "11_cloud_hybride.png": (1600, 720, "Mapping Local-GCP"),
    "12_architecture_globale.png": (1800, 900, "Architecture globale"),
    "13_eda_profils.png": (1600, 800, "EDA profils temporels"),
    "14_eda_correlations.png": (1200, 1000, "EDA correlations"),
    "15_pipeline_pretraitement.png": (1800, 640, "Pipeline pretraitement"),
    "16_comparaison_modeles.png": (1600, 900, "Comparaison modeles"),
    "17_predictions_vs_reel.png": (1800, 760, "Predictions vs reel"),
    "18_mlflow.png": (1800, 900, "MLflow experiments"),
    "19_stack_docker.png": (1800, 820, "Stack Docker"),
    "20_cicd_gitlab.png": (1600, 700, "CI/CD GitLab"),
    "21_agent_brain.png": (1800, 900, "Agent Brain architecture"),
    "22_rag_pipeline.png": (1800, 640, "Pipeline RAG"),
    "27_grafana.png": (1800, 860, "Grafana dashboard"),
    "28_streamlit.png": (1600, 900, "Streamlit app"),
}

COPIES = {
    "logo_universite.png": SRC / "logo-universite.png",
    "logo_organisme.png": SRC / "logo-organisme.png",
    "23_powerbi_executive.png": SRC / "13-dashboard-bi-executive.png",
    "24_powerbi_mlops.png": SRC / "17-powerbi-mlops.png",
    "25_powerbi_drift.png": SRC / "18-powerbi-drift.png",
    "26_powerbi_iot.png": SRC / "26-powerbi-iot-anomalies.png",
    "29_brain_dashboard.png": SRC / "19-brain-dashboard.png",
}


def font(sz: int):
    for n in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(n, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def build(name: str, w: int, h: int, label: str) -> None:
    img = Image.new("RGB", (w, h), (243, 246, 250))
    d = ImageDraw.Draw(img)
    for x in range(14, w - 14, 40):
        d.line([(x, 14), (min(x + 20, w - 14), 14)], fill=(180, 190, 205), width=3)
    f1, f2 = font(int(h * 0.06)), font(int(h * 0.034))
    d.text((w // 2, int(h * 0.42)), label, fill=(16, 58, 94), font=f1, anchor="mm")
    d.text((w // 2, int(h * 0.52)), "figures/" + name, fill=(110, 124, 140), font=f2, anchor="mm")
    img.save(HERE / name)


def main() -> None:
    for dst, src in COPIES.items():
        if src.exists():
            shutil.copy2(src, HERE / dst)
            print("copie", dst)
    for name, (w, h, label) in PLACEHOLDERS.items():
        p = HERE / name
        if not p.exists():
            build(name, w, h, label)
            print("gabarit", name)
    print("done ->", HERE)


if __name__ == "__main__":
    main()

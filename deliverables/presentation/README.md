# Présentation soutenance

Emplacement officiel des livrables de présentation PFE.


## Soutenance finale (36 slides — style legacy)

`powershell
python deliverables/presentation/build_presentation_soutenance_final.py
`

| Fichier | Description |
|---------|-------------|
| uild_presentation_soutenance_final.py | **Générateur soutenance finale** — style backup PPT + notebook 01-13 + screenshots v2 |
| Presentation_PFE_Energie_2026-08-02.pptx | Copie datée si les PPTX principaux sont ouverts dans PowerPoint |

Contenu : Title → Sommaire → Contexte → Partie 1 DS (13 figures notebook) → Partie 2 MLOps (Eraser pipeline) → Dashboards → Demo URLs → Merci.

## Fichiers

| Fichier | Description |
|---------|-------------|
| `Presentation_PFE_Energie.pptx` | **Présentation principale** (fil notebook UM6P final) |
| `Presentation_PFE_Energie_COMPLETE.pptx` | Copie synchronisée du même deck |
| `build_presentation_um6p_notebook.py` | **Générateur actuel** — slides = notebook final + figures |
| `build_presentation_complete.py` | Ancien générateur monorepo complet (legacy) |
| `soutenance.tex` | Source Beamer 16:9 |
| `soutenance.pdf` | PDF compilé |
| `soutenance_smart_campus.pptx` | PowerPoint soutenance (version simple) |
| `build_pptx.py` | Générateur PPTX soutenance |

Assets (images) : `../../assets/logos/`, `../../assets/screenshots/`, `../../assets/figures/`

## Regénérer la présentation (notebook final)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
python deliverables/presentation/build_presentation_um6p_notebook.py
```

Fermez les PPTX dans PowerPoint avant de régénérer.

## Plan (29 slides — fil notebook)

01 Contexte → 02 Données & EDA → 03 Outage BEFORE/AFTER → 04 Prévision XGBoost → 05 Train/Test → 06 IF + artefacts → 07 Bilan → Merci

## Focus UM6P (fin de projet — sans retoucher la data)

| Fichier | Usage |
|---------|--------|
| [`slides_um6p_5.md`](slides_um6p_5.md) | Plan oral 6 blocs (contexte → outage → fix → XGB → Train/Test → limites) |
| [`../docs/SOUTENANCE_UM6P_ML.md`](../docs/SOUTENANCE_UM6P_ML.md) | Script démo 5–8 min + checklist |
| `../../apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb` | **Notebook final** (EDA + outage + modèles + overfit + IF) |

Beamer `soutenance.tex` : section **UM6P campus — data quality & ML** (fil rouge, BEFORE/AFTER, WAPE, Train/Test, limites).

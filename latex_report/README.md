# Rapport LaTeX — CAMPUS Ω (PFE)

Mémoire de Projet de Fin d'Études — **ER-RAHOUTI Achraf**  
Master *Data Science & Artificial Intelligence* (UMI Meknès) × UM6P Benguerir (2025–2026)  
Encadrant terrain : **Khalid BABA** (UM6P)

## Contenu

| Fichier | Rôle |
|---------|------|
| `main.tex` | Document maître (page de garde, front matter, `\input` chapitres) |
| `chapters/ch1_contexte.tex` | Contexte institutionnel, problématique, Agile |
| `chapters/ch2_etat_art.tex` | État de l'art (Medallion, MLOps, IoT, BI) |
| `chapters/ch3_architecture_data.tex` | Architecture + ingénierie des données |
| `chapters/ch4_mlops_models.tex` | LightGBM, IF, PSI, FastAPI, MLflow |
| `chapters/ch5_bi_supervision.tex` | Power BI (placeholders) + Grafana / CC |
| `chapters/conclusion.tex` | Conclusion et perspectives |
| `biblio.bib` | Bibliographie BibTeX |
| `figures/` | Captures + logos + diagrammes (copie locale) |

## Compilation

Prérequis : MiKTeX, TeX Live ou TinyTeX (`pdflatex`, `bibtex`).

### Chaîne recommandée (pdflatex + bibtex)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\latex_report
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Ou, si `latexmk` est disponible :

```powershell
latexmk -pdf -interaction=nonstopmode main.tex
```

Le PDF compilé (août 2026) fait **87 pages** : `latex_report/main.pdf`.
Une copie jury est dans `deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf`.

> `latexmk` nécessite Perl sous MiKTeX Windows ; utiliser la chaîne `pdflatex` + `bibtex` ci-dessus.

### Alternatives

```powershell
# XeLaTeX (meilleure gestion Unicode / polices)
xelatex -interaction=nonstopmode main.tex
bibtex main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex

# LuaLaTeX
lualatex -interaction=nonstopmode main.tex
bibtex main
lualatex -interaction=nonstopmode main.tex
lualatex -interaction=nonstopmode main.tex
```

> **Note :** `main.tex` utilise `biblatex` avec `backend=bibtex`. Si vous préférez Biber :
> changez en `backend=biber` puis lancez `biber main` au lieu de `bibtex main`.

### MiKTeX — paquets manquants

À la première compilation, MiKTeX peut proposer d'installer automatiquement les paquets (`tcolorbox`, `siunitx`, `biblatex`, etc.). Accepter l'installation, puis relancer la chaîne.

## Remplacer les placeholders Power BI

1. Finaliser `campus_energy_CLEAN.pbix` (pages Executive / MLOps / Drift / IoT).
2. Capturer les pages → écraser `figures/12-powerbi-*.png` … `15-powerbi-*.png`.
3. Dans `chapters/ch5_bi_supervision.tex`, remplacer chaque environnement `pbiplaceholder` par :

```latex
\includegraphics[width=0.92\textwidth]{12-powerbi-executive.png}
```

## Sources des figures

- Stack UI : `docs/report-screenshots/` (copiés dans `figures/`)
- Blueprint : `assets/figures/chart_pipeline_v2_eraser_hd.png`
- Notebooks : `assets/figures/um6p_notebook/`
- Logos : assets Brain / Command Center (`logo-umi*.png`, `logo-um6p.png`)

## Aperçu PDF (agent / navigateur)

Pour que l’agent Cursor affiche la page de garde ou le PDF dans son navigateur MCP, voir **[PREVIEW.md](PREVIEW.md)** :

```powershell
powershell -File scripts/preview_pdf.ps1 -Compile
# → http://127.0.0.1:8765/preview/pdf-viewer.html?pdf=preview_cover.pdf
```

## Métriques verrouillées (exports 2026-08-04)

- Cutoff `2024-05-15` ; 3383 h outage (~19,3 %) ; Gold **13993** lignes
- LightGBM : WAPE **2,066 %**, RMSE **6,529**, MAE **4,848**, R² **0,9603**
- IF : **140** anomalies (~1 %)
- PSI max ≈ **6,97** (replay IoT)

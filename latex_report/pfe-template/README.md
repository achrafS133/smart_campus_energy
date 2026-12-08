# Template LaTeX PFE — Data Engineering / AI / Big Data

Projet modulaire pour rédiger un rapport de Projet de Fin d'Études (PFE) en
français, compatible **Overleaf**, **VS Code (LaTeX Workshop)** et **MiKTeX**.

**Auteur template :** ER-RAHOUTI Achraf  
**Encadrants :** Pr. YOUNESS OUBENAALLA (académique) · Khalid BABA (industriel)  
**Année :** 2025/2026

---

## Structure

```
pfe-template/
├── main.tex                 # Point d'entrée
├── preamble/packages.tex    # Packages, couleurs UMI, macros
├── chapters/                # Pages liminaires + 3 chapitres + conclusion
├── figures/                 # Dossier pour vos images (vide au départ)
├── biblio.bib               # Bibliographie BibTeX modèle
└── README.md
```

---

## Compilation (PowerShell / MiKTeX)

La bibliographie utilise **biblatex + biber** (et non BibTeX) :

```powershell
cd latex_report\pfe-template
pdflatex -interaction=nonstopmode main.tex
biber main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Le PDF généré est `main.pdf`.

### Overleaf

1. Créer un nouveau projet.
2. Uploader tout le dossier `pfe-template/`.
3. Dans *Menu → Settings*, vérifier **Compiler : pdfLaTeX** et
   **TeX Live ≥ 2021** ; Overleaf détecte biber automatiquement.

---

## Schémas TikZ intégrés (Ch.1–3)

Tous les schémas conceptuels sont **dessinés en TikZ** dans `figures/tikz/`,
aux couleurs CAMPUS Ω. Les seules images tierces sont les logos officiels de la
planche « Outils et technologies » ; chaque figure reste éditable directement en
LaTeX.

| Fichier | Figure | Chapitre |
|---------|--------|----------|
| `01-organigramme.tex` | Organigramme UM6P + encadrement | Ch.1 |
| `02-gantt-pfe.tex` | Gantt Avril → Septembre (24 semaines) | Ch.1 |
| `08-scrum-cycle.tex` | Cycle Scrum du PFE | Ch.1 |
| `03-data-lifecycle.tex` | Cycle de vie Data Engineering + undercurrents | Ch.2 |
| `04-medallion-architecture.tex` | Architecture Medallion B/S/G | Ch.2 |
| `11-lambda-kappa.tex` | Architectures Lambda et Kappa | Ch.2 |
| `05-etl-vs-elt.tex` | Comparaison ETL / ELT | Ch.2 |
| `06-gouvernance.tex` | Piliers de gouvernance des données | Ch.2 |
| `07-ia-hierarchie.tex` | IA ⊃ ML ⊃ DL + positionnement des modèles | Ch.2 |
| `10-cloud-hybride.tex` | Mapping Local ↔ GCP | Ch.2 |
| `13-stack-outils.tex` | Planche « Outils et technologies » (28 logos, 7 couches) | Ch.2 |
| `09-stack-local.tex` | Stack Docker locale (services et ports) | Ch.3 |

Inclus via `\inputtikzfig{nom-fichier}{légende}{label}`.

### Comment éditer un schéma

Chaque fichier est un `tikzpicture` autonome enveloppé dans `\resizebox`.
Modifier un libellé = éditer le texte du `\node` correspondant ; les styles
(`gtask`, `dlbox`, `gvpillar`, …) sont définis en tête de fichier.

### Logos de la planche « Outils et technologies »

Les 27 logos vivent dans `figures/logos/` (PNG haute résolution + PDF vectoriels
pour MinIO, LightGBM, MLflow, Parquet, Hugging Face et LangGraph). Pour
les régénérer :

```powershell
powershell -File ../../scripts/fetch_tool_logos.ps1        # idempotent
powershell -File ../../scripts/fetch_tool_logos.ps1 -Force # tout retélécharger
```

Le script copie les logos déjà versionnés dans `assets/logos/dlogos/` (y compris
Jupyter, Ollama et NVIDIA), télécharge les autres (Wikimedia Commons, sites
officiels, Simple Icons) et convertit les SVG en PDF via `svglib`. Si un logo manque, la cellule correspondante bascule automatiquement
sur un badge texte : la figure compile toujours, même hors ligne.

### Captures réelles (PNG)

Les 4 pages Power BI (`13-…executive`, `17-…mlops`, `18-…drift`,
`26-…iot-anomalies`) sont des captures recadrées sur la zone canevas, incluses
via `\includefig[largeur]{fichier.png}{légende}{label}`.

---

## Remplacer les placeholders

| Élément | Où modifier |
|---------|-------------|
| Titre du projet | `chapters/00_cover.tex`, `preamble/packages.tex` (pdftitle) |
| Université / organisme | `00_cover.tex`, en-têtes dans `packages.tex` |
| Texte `[NOM ...]` | Rechercher `\filltext{...}` dans les chapitres |
| Outils dans tableaux | `\toolcell{INSERT_TOOL}` ou remplacer directement |
| Problématique | `06_chapter1_contexte.tex` — macro `\problematique{...}` |

---

## Ajouter une figure

1. Copier l'image dans `figures/` (ex. `figures/architecture.png`).
2. Dans le chapitre concerné, remplacer le bloc `\figplaceholder` :

```latex
% Avant (placeholder)
\figplaceholder{5cm}{Légende}{fig:label}

% Après (image réelle)
\begin{figure}[H]
  \centering
  \includegraphics[width=0.8\textwidth]{architecture.png}
  \caption{Légende}
  \label{fig:label}
\end{figure}
```

---

## Macros utiles

| Macro | Usage |
|-------|-------|
| `\figplaceholder{hauteur}{légende}{label}` | Figure placeholder avec framebox |
| `\filltext{...}` | Texte italique entre crochets à remplir |
| `\toolcell{INSERT_TOOL}` | Cellule tableau pour nom d'outil |
| `\problematique{...}` | Encadré problématique (bleu UMI) |
| `\infobox{Titre}{Contenu}` | Encadré informatif |

---

## Bibliographie

- Entrées modèles dans `biblio.bib` (Zaharia/Spark, Kreps/Kafka, Databricks/Medallion, etc.).
- Citer dans le texte : `\cite{zaharia2010spark}`.
- Ajouter vos propres entrées BibTeX au fur et à mesure.

---

## Phase 2 — Migrer le contenu CAMPUS Ω (optionnel)

Le mémoire complet existe dans `latex_report/` (69 pages). Pour enrichir ce template :

1. Copier sections depuis `latex_report/chapters/` (ex. `ch4_mlops_models.tex`).
2. Remplacer placeholders par figures de `latex_report/figures/` ou `assets/figures/um6p_notebook/`.
3. Ajouter chapitres 4–5 (MLOps, BI/ROI) si structure 5 chapitres souhaitée.
4. Mettre à jour `main.tex` avec les nouveaux `\input`.

**Important :** ne pas éditer un `.pbix` par script (voir `AGENTS.md`). Power BI : ouvrir uniquement `campus_energy_CLEAN.pbix`.

---

## Packages inclus

`babel[french]`, `geometry` (2,5 cm), `graphicx`, `float`, `hyperref` (liens bleus),
`fancyhdr`, `titlesec`, `booktabs`, `tabularx`, `array`, `listings`, `acronym`, `xcolor`,
`biblatex`, `tcolorbox`, `tikz`, `enumitem`, `tocloft`, `setspace`.

---

## Métadonnées pré-remplies

- **Auteur :** ER-RAHOUTI Achraf
- **Encadrant académique :** Pr. YOUNESS OUBENAALLA
- **Encadrant industriel :** Khalid BABA
- **Année :** 2025/2026

Titre suggéré CAMPUS Ω (commenté dans `00_cover.tex`) :
*Plateforme d'Analyse Énergétique Dynamique — Jumeau Numérique UM6P Benguerir*.

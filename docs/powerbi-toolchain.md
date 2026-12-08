# Power BI toolchain — CAMPUS Ω (local, sans compte cloud)

> Dernière exécution : 2026-08-05 · Workspace : `C:\Users\MSI\Desktop\PFE_IDEA`

Ce document décrit les outils installés localement, la structure PBIP créée à partir de `campus_energy_backup.pbix`, et les commandes pour regénérer le rapport jury.

---

## 1. Outils installés

| Outil | Version | Emplacement / commande | Statut |
|-------|---------|------------------------|--------|
| **pbi-tools** (Desktop) | 1.2.0 | `tools/pbi-tools/pbi-tools.exe` | ✅ Extract OK · ❌ Compile PBIT (incompatibilité PBI Desktop 2.155) |
| **pbi-tools.core** (net9) | 1.2.0 | `tools/pbi-tools-net9/pbi-tools.core.exe` | ⚠️ Nécessite .NET 9 runtime (machine a .NET 10 seulement) |
| **pbix-mcp** | 0.9.78 | `pip install pbix-mcp` | ✅ Injection mesures DAX dans DataModel |
| **pbixray** | 0.15.3 | `pip install pbixray` | ✅ Lecture tables / mesures sans Desktop |
| **Power BI Desktop** | 2.155.756.0 | `C:\Program Files\Microsoft Power BI Desktop\bin` | ✅ Détecté par pbi-tools |
| **Tabular Editor** | — | Non installé | Optionnel (édition TMDL / relations) |
| **Chocolatey / winget** | choco 2.4.3 | — | `pbi-tools` dispo via `choco install pbi-tools` (non exécuté — install workspace-local préférée) |

### Installation rapide (reproductible)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA

# Python
pip install pbix-mcp pbixray

# pbi-tools (ZIP workspace — pas d'install système)
$dest = "tools\pbi-tools"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Invoke-WebRequest -Uri "https://github.com/pbi-tools/pbi-tools/releases/download/1.2.0/pbi-tools.1.2.0.zip" `
  -OutFile "$dest\pbi-tools.zip"
Expand-Archive "$dest\pbi-tools.zip" -DestinationPath $dest -Force
```

---

## 2. Artefacts produits

### Fichiers jury (ouvrir dans Power BI Desktop)

| Fichier | Pages | Mesures KPIs | ZIP OK | Usage |
|---------|-------|--------------|--------|-------|
| **`campus_energy_JURY_with_measures.pbix`** | 4 | **21** | ✅ | **Recommandé jury** — Executive + MLOps + Drift + IoT |
| `campus_energy_JURY.pbix` | 4 | 6 | ✅ | Pages seules (mesures manquantes sur cartes MLOps/Drift/IoT) |
| `campus_energy_backup.pbix` | 1 | 6 | ✅ | Secours minimal (Executive) |

Validation structure ZIP :

```powershell
python scripts/verify_pbix_zip.py campus_energy_JURY_with_measures.pbix
# Attendu : [OK] ... pages=['Executive', 'MLOps', 'Drift', 'IoT']
# DataModel = ZIP_STORED (0), dernière entrée du ZIP
```

### Projet PBIP (source Git)

```
powerbi/campus_energy/
├── campus_energy.pbip          # Pointeur projet (ouvrir dans PBI Desktop ≥ Oct 2023)
├── .pbixproj.json              # Métadonnées pbi-tools
├── Model/                      # TMDL — 8 tables CSV + KPIs (21 mesures)
│   ├── tables/KPIs.tmdl
│   └── relationships.tmdl      # mlflow_experiments → runs → metrics (run_id actif)
├── Report/
│   └── sections/
│       ├── 000_Executive/
│       ├── 001_MLOps/
│       ├── 002_Drift/
│       └── 003_IoT/
└── StaticResources/.../UM6P_Campus.json   # Thème #003366 / #1a1a2e
```

---

## 3. Pipeline de rebuild

### A. Extraction PBIX → PBIP (pbi-tools)

```powershell
& tools\pbi-tools\pbi-tools.exe extract campus_energy_backup.pbix `
  -extractFolder powerbi\campus_energy
```

Nécessite Power BI Desktop installé (utilise MSMDSRV en arrière-plan). **Aucun compte Microsoft requis.**

### B. Mesures DAX (21) — édition TMDL

Mesures dans `powerbi/campus_energy/Model/tables/KPIs.tmdl` (alignées sur `docs/powerbi-kpi-measures.dax`).

Relations MLflow :

- `mlflow_runs.experiment_id` → `mlflow_experiments.experiment_id` ✅
- `mlflow_run_metrics.experiment_id` → `mlflow_experiments.experiment_id` ✅
- `mlflow_run_metrics.run_id` → `mlflow_runs.run_id` ✅ **activée** (était inactive dans le backup)

### C. Pages MLOps / Drift / IoT — PBIP

```powershell
python scripts/build_pbip_pages.py
# Lit build_powerbi_report.py et crée Report/sections/001_* … 003_*
```

### D. Compile PBIP → PBIT (pbi-tools) — **bloqué actuellement**

```powershell
& tools\pbi-tools\pbi-tools.exe compile powerbi\campus_energy `
  -format PBIT -outPath campus_energy_JURY.pbit -overwrite
```

**Erreur observée** (PBI Desktop 2.155 vs pbi-tools 1.2.0) :

```
System.MissingMethodException: PowerBIPackager.Save(...)
```

**Contournement** : pipeline Python ci-dessous (repack ZIP correct).

### E. Pipeline Python PBIX (contournement compile)

```powershell
# 1. Exporter données fraîches (optionnel)
python scripts/export_powerbi_data.py

# 2. Ajouter 3 pages au Layout (depuis backup qui s'ouvre)
python scripts/build_powerbi_report.py `
  --input campus_energy_backup.pbix `
  --output campus_energy_JURY.pbix

# 3. Injecter 15 mesures manquantes (pbix-mcp + repack sûr)
python scripts/inject_powerbi_measures.py `
  --input campus_energy_JURY.pbix `
  --output campus_energy_JURY_with_measures.pbix

# 4. Valider
python scripts/verify_pbix_zip.py campus_energy_JURY_with_measures.pbix
```

Le helper `scripts/pbix_repack.py` préserve l'ordre ZIP et `DataModel` non compressé — **ne pas** repacker manuellement avec `zipfile` en mode alphabétique.

---

## 4. Thème UM6P (PBIP — **pas** le thème jury)

> ⚠️ **Obsolète pour le livrable.** Le thème du rapport jury est
> `docs/powerbi-theme-campus-omega.json` (clair : navy `#003366` + teal `#0096A0`,
> cartes blanches) — voir [`powerbi-theme-apply.md`](./powerbi-theme-apply.md).
> Le tableau ci-dessous documente seulement le contenu historique du fichier PBIP.

Couleurs intégrées dans `StaticResources/.../UM6P_Campus.json` :

| Rôle | Hex |
|------|-----|
| Primary / tableAccent | `#003366` |
| Dark foreground | `#1a1a2e` |
| Accent | `#0066CC` |
| Background light | `#F3F6FA` |

Appliqué via `Report/report.json` → `themeCollection.baseTheme.name = "UM6P_Campus"`.

---

## 5. Vérifications structurelles

### ZIP (automatisé)

```powershell
python scripts/verify_pbix_zip.py campus_energy_backup.pbix campus_energy_JURY_with_measures.pbix
```

Critères :

1. Première entrée = `Version`
2. Dernière entrée = `DataModel`
3. `DataModel.compress_type = 0` (STORED)

### Mesures (pbixray)

```powershell
python -c "from pbixray import PBIXRay; p=PBIXRay('campus_energy_JURY_with_measures.pbix'); print(len(p.dax_measures), p.dax_measures['Name'].tolist())"
# Attendu : 21 mesures
```

### Comparaison backup vs jury

| Propriété | backup | JURY+mesures |
|-----------|--------|--------------|
| Entrées ZIP | 9 | 9 |
| DataModel compress | STORED (0) | STORED (0) |
| Pages | 1 | 4 |
| Taille | ~230 KB | ~279 KB (+ mesures + layout) |

**Byte-for-byte** : impossible (Layout et DataModel modifiés). La structure ZIP reste conforme aux attentes Desktop.

---

## 6. Ouvrir le rapport (utilisateur)

### Option 1 — PBIX jury (recommandé)

1. Fermer toute instance Power BI Desktop ouverte sur un `.pbix` du repo.
2. Double-clic sur **`campus_energy_JURY_with_measures.pbix`**.
3. Vérifier 4 onglets : Executive, MLOps, Drift, IoT.
4. Si erreur « fichier corrompu » : ouvrir `campus_energy_backup.pbix` puis recopier les mesures depuis `docs/powerbi-kpi-measures.dax`.

### Option 2 — Projet PBIP (édition Git)

1. Power BI Desktop → **Fichier → Ouvrir → Parcourir les fichiers de rapport**.
2. Sélectionner `powerbi/campus_energy/campus_energy.pbip`.
3. Les sources CSV pointent vers les chemins embarqués au moment de la création du backup — si les données changent, **Transformer les données → Source** ou regénérer depuis `data/powerbi_exports/`.

### Option 3 — PBIT (quand compile fonctionnera)

Après résolution incompatibilité pbi-tools / Desktop :

```powershell
& tools\pbi-tools\pbi-tools.exe compile powerbi\campus_energy -format PBIT -outPath campus_energy_JURY.pbit -overwrite
```

PBIT exige un **Refresh** à l'ouverture (credentials locaux fichiers CSV — pas de compte cloud).

---

## 7. Ce qui reste manuel dans Desktop

| Élément | Automatisé | Desktop requis |
|---------|------------|----------------|
| 4 pages + visuels | ✅ scripts | Affinage pixel-perfect |
| 21 mesures KPIs | ✅ inject / TMDL | Format % sur cartes (optionnel) |
| Relations MLflow | ✅ TMDL | Vérifier diagramme modèle |
| Thème UM6P | ✅ JSON | Preview couleurs cartes |
| Compile PBIT via pbi-tools | ❌ version mismatch | Attendre MAJ pbi-tools ou .NET 9 |
| Publication Service | — | Compte M365 (hors scope PFE) |

---

## 8. Dépannage

| Symptème | Cause | Action |
|----------|-------|--------|
| PBIX « corrompu » | ZIP mal repacké | Utiliser `pbix_repack.py` ; jamais `ZipFile.write` sans ordre source |
| `PermissionError` inject | Desktop verrouille le fichier | Fermer Desktop ; `--output` vers nouveau nom |
| pbi-tools compile crash | API Packaging Desktop 2.155 | Pipeline Python §3.E ou installer .NET 9 + `pbi-tools.core` |
| Cartes vides MLOps | Mesures absentes | Ouvrir `*_with_measures.pbix` ou relancer inject |
| Données périmées | Exports MLflow/API | `python scripts/export_powerbi_data.py` puis refresh Desktop |

---

## 9. Références

- [pbi-tools CLI](https://pbi.tools/cli/)
- [pbix-mcp](https://github.com/d0nk3yhm/pbix-mcp)
- [pbixray](https://github.com/Hugoberry/pbixray)
- Guide construction : `docs/powerbi-build-guide.md`
- Mesures DAX : `docs/powerbi-kpi-measures.dax`
- Spec pages 2–4 : `docs/powerbi-pages-2-3-4.json`

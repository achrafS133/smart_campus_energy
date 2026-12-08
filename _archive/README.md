# Archive — fichiers hors flux actif

Ce dossier regroupe des artefacts **non nécessaires à la soutenance** : code legacy, doublons PBIX, rapports dupliqués, builders PPT obsolètes, extractions temporaires. Rien ici n'est importé par la stack de production (`apps/ml-api`, `apps/brain`, docker-compose).

> **Politique :** déplacement conservateur — restauration possible via `Move-Item` inverse.

---

## Contenu (mise à jour soumission 2026-09-09)

| Dossier | Origine | Motif |
|---------|---------|--------|
| `legacy-backend/` | `backend/` | OMEGA V4 aggregator — remplacé par `apps/ml-api` + `apps/brain` |
| `platform/` | `platform/` | Ancien mémoire / EDA / présentation — remplacé par `latex_report/` + `deliverables/` |
| `smart-eng-full/` | `Smart-Eng/` | Artefacts MLflow orphelins |
| `duplicate-rapports/` | `rapport_PFE_finalinsperition/`, ZIP rapport | Doublons de `_ref_rapport_pfe/` |
| `root-clutter/pbix-variants/` | Racine repo | Variantes PBIX (canonique : `campus_energy_CLEAN.pbix`) |
| `root-clutter/images/` | Racine repo | PNG/JPEG dupliqués (copies dans `assets/` ou `latex_report/figures/`) |
| `pbix-extracts/` | `_tmp_clean_extract/` | Extraction PBIX scratch |
| `presentation-builders/` | `deliverables/presentation/build_*.py` | Générateurs PPT legacy (canonique : `build_jury_minimal.py`) |
| `presentation-backups/` | (existant) | Backups PPT datés |
| `root-clutter/` | (existant) | `audit.pdf`, etc. |
| `smart-eng-temp/` | (existant) | Probes notebook |

---

## Restauration

```powershell
# Exemple : restaurer backend legacy
Move-Item _archive\legacy-backend\backend backend

# Exemple : restaurer un PBIX
Move-Item _archive\root-clutter\pbix-variants\campus_energy_JURY.pbix .
```

---

*Archivé pour soumission administration — stack active : `apps/` + `scripts/start_demo.ps1`.*

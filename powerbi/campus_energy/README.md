# CAMPUS Ω — Power BI PbixProj / PBIP

Projet source extrait de `campus_energy_backup.pbix` via **pbi-tools 1.2.0**.

## Structure

- **4 pages** : Executive, MLOps, Drift, IoT
- **21 mesures DAX** dans `Model/tables/KPIs.tmdl`
- **Thème UM6P** : `#003366` / `#1a1a2e` (`StaticResources/.../UM6P_Campus.json`)

## Relations (modèle sémantique)

Identique au modèle **`campus_energy_CLEAN.pbix`** (extrait Desktop, sans tables date auto) :

- **MLflow** : `experiments` ← `run_metrics` ; lien `run_metrics.run_id` → `runs` **inactif**
- **Production** : `model_metrics_summary.rmse` → `um6p_model_comparison.RMSE` (actif, pas de hub)
- **Ne pas** éditer les relations à la main via TMDL (IDs internes Desktop) — utiliser la vue Modèle dans Desktop

Validation auto : `powershell -File scripts/validate_powerbi.ps1`

Recharger dans Desktop : fermer/réouvrir `campus_energy_NV.pbip` puis **Actualiser** les données.

## Ouvrir

**Power BI Desktop** → Fichier → Ouvrir → `campus_energy_NV.pbip`
(sélectionner le fichier `.pbip`, pas le dossier)

Puis **Fichier → Enregistrer sous** → `campus_energy_JURY_MANUAL.pbix`.
C'est **Desktop** qui écrit le `.pbix`.

## ⛔ Ne PAS utiliser pour produire le livrable

Les commandes ci-dessous réécrivent le binaire `DataModel` signé par Desktop et
produisent des fichiers que Desktop refuse d'ouvrir
(*« Unable to open document: encrypted or corrupted »*) :

```
scripts/build_powerbi_report.py      ← INTERDIT
scripts/inject_powerbi_measures.py   ← INTERDIT
scripts/pbix_repack.py               ← INTERDIT
pbi-tools compile                    ← INTERDIT
scripts/build_pbip_pages.py          ← cible l'ancien layout pbi-tools, alimente la chaîne ci-dessus
```

C'est ce qui a corrompu `campus_energy_JURY*.pbix`, `*_COMPLETE*`, `*_FIXED*`, `*_v2*`.

## ✅ Modifier les pages par script (sûr)

Édition **texte** du PBIP — aucun `.pbix` touché :

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/build_mlops_page.py --check   # aperçu
python scripts/build_mlops_page.py           # applique (idempotent)
```

Guide complet : [`docs/powerbi-pbip-programmatic.md`](../../docs/powerbi-pbip-programmatic.md)

## Regénérer tout le projet depuis zéro

```powershell
node powerbi/build_native_pbip.js       # ⚠ rmrf + reconstruit TOUT depuis _tmp_clean_extract/Model
python scripts/build_mlops_page.py      # rejouer derrière : le rebuild écrase la page MLOps
```

Documentation complète : [`docs/powerbi-toolchain.md`](../../docs/powerbi-toolchain.md)

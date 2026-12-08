# Power BI — Génération programmatique SÛRE (PBIP / PBIR)

> **Réponse courte** : oui, on peut générer les pages par script — **à condition de
> passer par le projet PBIP (texte)** et jamais par le `.pbix` (binaire).

---

## 1. Pourquoi c'est autorisé (et le repack `.pbix` ne l'est pas)

| Opération | Verdict | Raison |
|-----------|---------|--------|
| Écrire dans un `.pbix` (ZIP + `DataModel`) | ❌ **Interdit** | `DataModel` est un binaire signé par Desktop. Le réécrire casse l'intégrité interne → *« encrypted or corrupted »*. |
| Écrire du **PBIR JSON + TMDL** dans un dossier `.pbip` | ✅ **Sûr** | Format texte documenté par Microsoft. **Desktop** compile le dossier et produit lui-même le `.pbix` via *Enregistrer sous*. |

La règle n° 2 de `AGENTS.md` vise la première ligne. La seconde est une opération
différente : **aucun script n'écrit un seul octet de `.pbix`**.

**Scripts interdits** (réécrivent le binaire) :
`scripts/build_powerbi_report.py`, `scripts/inject_powerbi_measures.py`,
`scripts/pbix_repack.py`, et tout `pbi-tools compile`.

**Scripts sûrs** (texte uniquement) :
`scripts/build_mlops_page.py`, `powerbi/build_native_pbip.js`,
`scripts/export_powerbi_data.py`.

---

## 2. Structure du projet

```
powerbi/campus_energy/
├── campus_energy.pbip                     ← ouvrir CE fichier dans Desktop
├── campus_energy.Report/
│   ├── definition.pbir                    → byPath vers le SemanticModel
│   ├── definition/
│   │   ├── report.json                    thème + resourcePackages
│   │   ├── pages/pages.json               ordre des pages
│   │   └── pages/<pageId>/
│   │       ├── page.json                  taille, fond de canevas
│   │       └── visuals/<visualId>/visual.json
│   └── StaticResources/RegisteredResources/   thème + images
└── campus_energy.SemanticModel/
    └── definition/
        ├── relationships.tmdl
        └── tables/*.tmdl                  colonnes, mesures DAX, partitions M
```

Schémas utilisés : `visualContainer/2.9.0`, `page/1.0.0`, `report/1.0.0`, `pbir 4.0`.

---

## 3. Générer la page MLOps

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA

python scripts/build_mlops_page.py --check    # aperçu, n'écrit rien
python scripts/build_mlops_page.py            # applique
```

Le script est **idempotent** : une seconde exécution affiche `0 change(s)`.

### Ce qu'il produit

| Zone | Visuel | Position (1280×720) |
|------|--------|---------------------|
| Bandeau | `textbox` titre + sous-titre | 24, 16 · 1000×56 |
| KPI | `cardVisual` ×4 — Runs MLflow · Meilleur WAPE · Modèle champion · Charge moyenne | 24, 88 · 1232×108 |
| Haut gauche | `clusteredBarChart` — WAPE % par modèle (8) | 24, 208 · 610×240 |
| Haut droite | `tableEx` — model / WAPE_% / RMSE / MAE / R2 | 650, 208 · 606×240 |
| Bas gauche | `lineChart` — `campus_load_kw` + `rolling_mean_24h` | 24, 464 · 610×232 |
| Bas droite | `tableEx` — runs MLflow × métriques | 650, 464 · 606×232 |

### Correctifs modèle appliqués au passage

| Correctif | Pourquoi |
|-----------|----------|
| Active `mlflow_run_metrics.run_id → mlflow_runs.run_id` | Était `isActive: false` → le tableau des runs ne pouvait pas résoudre |
| **Supprime** `model_metrics_summary.rmse ↔ um6p_model_comparison.RMSE` | Jointure auto-détectée sur une **valeur flottante** (6.529 des deux côtés), en `bothDirections` → filtrait le comparatif 8 modèles à la seule ligne LightGBM |
| `summarizeBy: sum → none` sur les colonnes affichées telles quelles | Évite les axes « Somme de WAPE_% » |
| `formatString` explicites | `wape_pct` vaut **2.066** (déjà en %) → le format *Pourcentage* afficherait **206,60 %** |
| Thème → `CampusOmegaLight-*.json` | Remplace l'ancien `UM6P_Campus` sombre (`#1a1a2e`) |

### Mesures ajoutées à `KPIs.tmdl`

`Meilleur Modèle WAPE`, `Meilleur Modèle Nom`, `Couleur Barre Modèle`,
`WAPE Run`, `RMSE Run`, `MAE Run`, `R2 Run`.

> `Couleur Barre Modèle` colore LightGBM en teal `#0096A0` et les 7 autres en navy —
> le champion se lit instantanément.

> Le tableau des runs utilise des **mesures en colonnes** plutôt qu'une matrice
> filtrée : même résultat, sans dépendre du schéma `filterConfig`. Le run
> `um6p-anomaly-if-register` affiche des blancs — normal, il ne loggue pas de
> métriques de régression.

---

## 4. Ouvrir et produire le livrable

1. **Power BI Desktop** → *Fichier → Ouvrir* →
   `powerbi/campus_energy/campus_energy.pbip`
   *(sélectionner le fichier `.pbip`, pas le dossier)*
2. Vérifier la page **MLOps**
3. *Accueil → Actualiser* si les CSV ont bougé
4. *Fichier → **Enregistrer sous*** → `campus_energy_JURY_MANUAL.pbix`

C'est **Desktop** qui écrit le `.pbix`. Aucun script n'y touche.

### Contrôles

- [ ] Carte *Meilleur WAPE* = **2.07 %** (ni `206,60 %` ni `2,066`)
- [ ] Carte *Modèle champion* = **LightGBM**
- [ ] Barres : **8 modèles** (si une seule → la jointure parasite est revenue)
- [ ] LightGBM en teal, les autres en navy
- [ ] Courbe chronologique, 2 séries
- [ ] Tableau runs : 3 lignes renseignées, 1 vide (run anomalie)

---

## 5. Si Desktop refuse le dossier

### « Issues were found — Expected '$schema' property … to follow patterns »

Desktop **valide strictement** les URLs `$schema` des fichiers projet et refuse
tout le projet si une seule est fausse (il retombe alors sur un rapport
*Untitled* vide).

| Fichier | `$schema` attendu |
|---------|-------------------|
| `campus_energy.pbip` | `…/fabric/**pbip/pbipProperties**/1.0.0/schema.json` |
| `campus_energy.Report/definition.pbir` | `…/fabric/item/report/definitionProperties/1.0.0/schema.json` |
| `campus_energy.SemanticModel/definition.pbism` | `…/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json` |

⚠️ Piège : pour le `.pbip` c'est **`fabric/pbip/pbipProperties`**, et non
`fabric/item/pbip/definitionProperties` — `build_native_pbip.js` émettait la
mauvaise (corrigé).

**Correctif** :

```powershell
python scripts/build_mlops_page.py     # remet les 3 $schema d'aplomb
```

Puis **fermer la fenêtre Desktop vide** avant de rouvrir le `.pbip`.

### « Cannot read … model.tmdl — Only text with UTF8 encoding without BOM is supported »

Les TMDL doivent être en **UTF-8 sans BOM**. `pbi-tools` extrait avec BOM et
`build_native_pbip.js` recopiait tel quel → **les 18 fichiers** du modèle en
avaient un.

```powershell
python scripts/build_mlops_page.py     # strip_boms() nettoie tout le projet
```

Corrigé aussi à la source dans `build_native_pbip.js` (strip après `cpSync`).

> ⚠️ Attention en éditant un `.tmdl` à la main : PowerShell `Out-File`/`Set-Content`
> et VS Code « UTF-8 with BOM » réintroduisent le BOM. Toujours enregistrer en
> **UTF-8** simple, puis relancer le script pour vérifier.

### « Required property 'reportVersionAtImport' … /themeCollection/customTheme »

Le bloc `themeCollection.customTheme` de `report.json` doit contenir **trois**
propriétés — `name`, `reportVersionAtImport`, `type` :

```json
"customTheme": {
  "name": "CampusOmegaLight-a1c93f.json",
  "reportVersionAtImport": "5.55",
  "type": "RegisteredResources"
}
```

Le script préserve désormais la valeur existante (défaut `5.55`).

### « There are ambiguous paths between 'mlflow_run_metrics' et 'mlflow_experiments' »

Deux chemins menaient à `mlflow_experiments` une fois la relation `run_id` activée.
Le script supprime le raccourci `mlflow_run_metrics.experiment_id → mlflow_experiments`
et conserve l'étoile correcte :

```
mlflow_experiments (1) → mlflow_runs (N) → mlflow_run_metrics (N)
```

### « A cyclic reference was encountered during evaluation » (N queries blocked)

Cause probable : la **date/heure automatique**. Power BI génère une table calculée
`LocalDateTable_*` par colonne datetime, et la colonne source porte un bloc
`variation` qui pointe en retour vers cette table → boucle d'évaluation.

Le script supprime tout ce dispositif :

- `__PBI_TimeIntelligenceEnabled = 1 → 0`
- 7 tables (`DateTableTemplate_*` + 6 `LocalDateTable_*`)
- 6 relations vers ces tables
- 6 blocs `variation` dans les tables sources

Aucune perte : toutes les colonnes date du modèle sont des horodatages
`exported_at` (instant d'export) — une hiérarchie Année/Trimestre/Mois dessus n'a
aucun sens, et aucun visuel du rapport n'en utilisait.

Si l'erreur persiste, diagnostic définitif :
**Accueil → Transformer les données** → sélectionner la requête en échec →
l'erreur réelle s'affiche sur l'étape fautive.

### Autres cas

PBIR exige parfois l'option en préversion :
**Fichier → Options → Fonctionnalités en préversion → *Format de rapport PBIR*** →
redémarrer Desktop.

Si ça bloque toujours, replier sur le runbook manuel — il reste valide et décrit
exactement la même page :
**[`powerbi-page-mlops-runbook.md`](./powerbi-page-mlops-runbook.md)**.

Le fond de canevas est la partie la plus incertaine du schéma. En cas d'erreur
d'ouverture, relancer sans lui puis le poser à la main (3 clics, §3 du guide thème) :

```powershell
python scripts/build_mlops_page.py --no-background
```

---

## 6. Limites

- Le script ne traite **que** la page MLOps. Drift et IoT restent tels que
  `build_native_pbip.js` les a générés (thème sombre, pas de fond).
- Les partitions M portent des chemins **absolus**
  (`C:\Users\MSI\Desktop\PFE_IDEA\data\powerbi_exports\*.csv`) — à corriger sur
  une autre machine.
- `powerbi/build_native_pbip.js` **écrase tout** le dossier (`rmrf`) depuis
  `_tmp_clean_extract/Model`. Le relancer annulerait ce travail : reprendre alors
  `python scripts/build_mlops_page.py` derrière.

---

*CAMPUS Ω — UM6P Benguerir · génération PBIP texte, aucune écriture `.pbix`.*

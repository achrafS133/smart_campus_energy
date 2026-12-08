# Power BI — Construction manuelle SAFE (sans édition script des .pbix)

> **Objectif** : reconstruire le dashboard CAMPUS Ω dans Power BI Desktop **sans jamais modifier** le binaire ZIP / Layout JSON / DataModel d'un `.pbix`.  
> Les fichiers produits par `build_powerbi_report.py`, `inject_powerbi_measures.py` ou repack Python provoquent l'erreur Desktop :  
> **« Unable to open document: encrypted or corrupted »**.

---

## 1. Fichier de départ canonique

| Fichier | Statut | Action |
|---------|--------|--------|
| **`campus_energy_CLEAN.pbix`** | ✅ **Point de départ** | Copie identique (SHA256) de `campus_energy_backup.pbix` |
| `campus_energy_backup.pbix` | ✅ Équivalent | Même fichier que CLEAN — 1 page Executive, 6 mesures DAX |
| `campus_energy.pbix.pbix` | ✅ Équivalent | Doublon du backup (nom accidentel) |

**Ouvrir dans Desktop** : `C:\Users\MSI\Desktop\PFE_IDEA\campus_energy_CLEAN.pbix`

Contenu connu du fichier propre :
- **1 page** : Executive Summary (cartes WAPE, charge, anomalies, PSI + courbe charge)
- **6 mesures** dans la table `KPIs` : WAPE Production, RMSE Production, R2 Production, Charge Actuelle kW, Anomalies Count, PSI Max Global
- **8 tables CSV** déjà importées (chemins absolus vers `data/powerbi_exports/`)

---

## 2. Fichiers à IGNORER (corrompus pour Desktop)

Ne pas ouvrir, ne pas committer comme livrable jury :

| Fichier | Problème |
|---------|----------|
| `campus_energy_v2.pbix` | Layout JSON réécrit par script |
| `campus_energy_FIXED.pbix` | Idem |
| `campus_energy_COMPLETE.pbix` | DataModel + Layout modifiés |
| `campus_energy_JURY.pbix` | Pages injectées par script |
| `campus_energy_JURY_with_measures.pbix` | DataModel DAX injecté (pbix-mcp) |
| `campus_energy_v2_with_measures.pbix` | Idem |
| `campus_energy.pbix` | Variante légèrement différente du backup — non validée |

> **Pourquoi l'erreur malgré un ZIP valide ?**  
> Power BI Desktop exige un `DataModel` binaire signé/chiffré par Desktop. Les scripts Python/pbi-tools qui réécrivent `Report/Layout` ou injectent des mesures dans `DataModel` cassent cette intégrité interne — le ZIP reste lisible mais Desktop refuse l'ouverture.

**Scripts interdits pour produire le livrable final** :
- `scripts/build_powerbi_report.py`
- `scripts/inject_powerbi_measures.py`
- Tout repack ZIP manuel de `.pbix`

**Script autorisé** (données uniquement) :
- `scripts/export_powerbi_data.py` — régénère les CSV, ne touche pas aux `.pbix`

---

## 3. Rafraîchir les données CSV (avant ou pendant la session)

Prérequis : stack locale démarrée (`make stack-up` ou `scripts/start_demo.ps1`).

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/export_powerbi_data.py
```

Vérifier `data\powerbi_exports\export_manifest.json` — toutes les entrées `"success": true`.

### 3.1 Les 8 CSV importables (+ 2 fichiers référence)

| # | Fichier CSV | Lignes typiques | Rôle |
|---|-------------|-----------------|------|
| 1 | `mlflow_experiments.csv` | 2 | Dimension expériences MLflow |
| 2 | `mlflow_runs.csv` | 4 | Runs d'entraînement |
| 3 | `mlflow_run_metrics.csv` | 21 | Métriques par run (WAPE, anomalies…) |
| 4 | `model_metrics_summary.csv` | 1 | KPI production (WAPE 2,066 %) |
| 5 | `um6p_model_comparison.csv` | 8 | Comparaison modèles campus |
| 6 | `drift_features.csv` | 5 | PSI par feature + ligne globale |
| 7 | `um6p_gold_sample.csv` | 500 | Série charge campus (features Gold) |
| 8 | `api_prometheus_metrics.csv` | ~19 | Compteurs API / latence |

**Non importés** (référence seulement) :
- `drift_status.json` — même contenu que la ligne globale de `drift_features.csv`
- `export_manifest.json` — journal d'export
- `model_metrics_summary.json`, `um6p_gold_sample_manifest.json` — métadonnées

Dossier source : `C:\Users\MSI\Desktop\PFE_IDEA\data\powerbi_exports\`

---

## 4. Workflow Desktop — partir de CLEAN

### Étape A — Ouvrir et actualiser

1. **Power BI Desktop** → **Fichier → Ouvrir** → `campus_energy_CLEAN.pbix`
2. Si les CSV ont changé : **Accueil → Transformer les données** → pour chaque requête, vérifier que le chemin pointe vers `data\powerbi_exports\<fichier>.csv`
3. **Accueil → Actualiser** (ou **Fermer et appliquer** depuis Power Query)

> Si vous partez de zéro (nouveau rapport vide), suivez la section **4b** ci-dessous à la place.

### Étape B — Vérifier le modèle existant (CLEAN)

Le backup contient déjà les 8 tables. Vérifier dans **Vue Modèle** :

**Relations actives (créer si absentes)** :

| Table 1 (1) | Table 2 (N) | Colonne | Cardinalité |
|-------------|-------------|---------|-------------|
| `mlflow_experiments` | `mlflow_runs` | `experiment_id` | 1:N, filtre unique |
| `mlflow_runs` | `mlflow_run_metrics` | `run_id` | 1:N, filtre unique |

**Tables sans relation** (snapshots indépendants — refuser les relations auto proposées) :
- `model_metrics_summary`, `um6p_model_comparison`, `drift_features`, `um6p_gold_sample`, `api_prometheus_metrics`

### Étape 4b — Import from scratch (nouveau rapport)

Si vous préférez un fichier neuf plutôt que CLEAN :

1. **Fichier → Enregistrer sous** → `campus_energy_JURY_MANUAL.pbix`
2. **Accueil → Obtenir des données → Texte/CSV**
3. Importer dans cet ordre (délimiteur virgule, UTF-8, **Transformer les données**) :

| Ordre | Fichier | Renommer requête |
|-------|---------|------------------|
| 1 | `mlflow_experiments.csv` | `mlflow_experiments` |
| 2 | `mlflow_runs.csv` | `mlflow_runs` |
| 3 | `mlflow_run_metrics.csv` | `mlflow_run_metrics` |
| 4 | `model_metrics_summary.csv` | `model_metrics_summary` |
| 5 | `um6p_model_comparison.csv` | `um6p_model_comparison` |
| 6 | `drift_features.csv` | `drift_features` |
| 7 | `um6p_gold_sample.csv` | `um6p_gold_sample` |
| 8 | `api_prometheus_metrics.csv` | `api_prometheus_metrics` |

#### Transformations Power Query

**`mlflow_runs`** — colonnes datetime :
```powerquery
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[start_time_ms]/1000)   // → start_time, Date/heure
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[end_time_ms]/1000)     // → end_time, Date/heure
```

**`mlflow_run_metrics`** :
```powerquery
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[metric_timestamp_ms]/1000)  // → metric_timestamp
```

**`um6p_gold_sample`** : `event_ts` → Date/heure, trier `event_ts` croissant.

**`drift_features`** : colonne `is_global_row` = `[feature] = null or [feature] = ""` → Vrai/Faux.

**`model_metrics_summary`** : `model_loaded`, `anomaly_loaded`, `telemetry_loop` → Vrai/Faux.

**Accueil → Fermer et appliquer**

#### Types de colonnes (référence)

| Table | Colonnes clés | Type Power BI |
|-------|---------------|---------------|
| `mlflow_experiments` | experiment_id | Nombre entier |
| `mlflow_runs` | experiment_id, start_time_ms, end_time_ms | Entier / Date-heure (via M) |
| `mlflow_run_metrics` | metric_key, metric_value | Texte / Décimal |
| `model_metrics_summary` | wape_pct, rmse, mae, r2 | Décimal |
| `um6p_model_comparison` | WAPE_%, RMSE, MAE, R2 | Décimal |
| `drift_features` | psi, max_psi, window | Décimal / Entier |
| `um6p_gold_sample` | event_ts, campus_load_kw | Date-heure / Décimal |
| `api_prometheus_metrics` | metric_name, value | Texte / Décimal |

---

## 5. Table KPIs + mesures DAX

### 5.1 Créer la table (si absente)

**Modélisation → Nouvelle table** :
```dax
KPIs = ROW("Placeholder", 1)
```

Masquer la colonne `Placeholder` (clic droit → Masquer dans les outils de rapport).

### 5.2 Mesures à créer

Source complète : [`docs/powerbi-kpi-measures.dax`](./powerbi-kpi-measures.dax)

**Déjà dans CLEAN (6)** — vérifier qu'elles existent :
- WAPE Production, RMSE Production, R2 Production
- Charge Actuelle kW, Anomalies Count, PSI Max Global

**À ajouter manuellement (15)** pour les pages MLOps / Drift / IoT :

| Mesure | Valeur attendue |
|--------|-----------------|
| Runs MLflow | 4 |
| Meilleur WAPE Entraînement | 2,066 |
| Meilleur Modèle WAPE | (min WAPE_%) |
| Meilleur Modèle Nom | LightGBM |
| Charge Moyenne kW | ~222 |
| Drift Statut Global | significant |
| Drift Fenêtre | 500 |
| Features Drift Significant | 4 |
| Anomaly Rate | 0,010005 |
| Anomaly Rate Pct | 1,0 % |
| Mean Load Normal | 222,97 kW |
| Mean Load Anomaly | 229,51 kW |
| Prédictions Total | 570 |
| Anomaly Checks Total | 567 |
| Latence Anomalie Moy ms | ~18,9 |

**Optionnelles** (formatage / cartes extra) : voir section « OPTIONNEL » dans `powerbi-kpi-measures.dax`.

### 5.3 Formatage des mesures

> ⚠️ **Ne pas utiliser le format « Pourcentage » pour le WAPE.** `wape_pct` vaut déjà
> **2.066** (unité = %). Le format Pourcentage de Power BI multiplie par 100 →
> la carte afficherait **206,60 %**. Utiliser une **chaîne de format personnalisée**.

| Mesure | Format | Rendu |
|--------|--------|-------|
| WAPE Production | Personnalisé `0.00 " %"` | `2.07 %` |
| PSI Max Global | Nombre, 2 décimales | `6.97` |
| RMSE Production, charges kW | Personnalisé `0.0 " kW"` | `6.5 kW` |
| R2 Production | Nombre, 4 décimales | `0.9603` |
| Meilleur WAPE Entraînement | Personnalisé `0.00 " %"` | `2.07 %` |
| Anomaly Rate | **Pourcentage**, 2 décimales | `1.00 %` |
| Anomaly Rate Pct | Personnalisé `0.00 " %"` | `1.00 %` |

Pour `Anomaly Rate` (= 0,010005) le format Pourcentage est **correct** : c'est une
fraction. Préférer cette mesure à `Anomaly Rate Pct` (qui, formatée en Pourcentage,
donnerait 100,05 %).

**Où** : sélectionner la mesure → onglet **Outils de mesure** → **Format** →
**Personnalisé** → saisir la chaîne.

---

## 6. Construire les 4 pages manuellement

Thème : **clair** — navy `#003366`, teal `#0096A0`, cartes blanches, fonds de page à 88 %
de transparence. Palette complète + couleurs de jauge : **[`powerbi-theme-apply.md`](./powerbi-theme-apply.md)**
(source de vérité). L'ancienne recommandation sombre (`#1a1a2e` / `#2ECC71` / `#E74C3C`)
est abandonnée : contraste insuffisant au vidéoprojecteur et à l'impression PDF.

### Page 1 — Executive Summary (déjà dans CLEAN)

Titre : `CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir`

| Zone | Visuel | Champs |
|------|--------|--------|
| Bandeau ×4 | Carte | `[WAPE Production]`, `[Charge Actuelle kW]`, `[Anomalies Count]`, `[PSI Max Global]` |
| Bandeau ×3 | Carte | `[RMSE Production]`, `[R2 Production]`, `[Stack OK]` *(optionnel)* |
| Centre gauche | Graphique en courbes | X : `um6p_gold_sample[event_ts]` · Y : `campus_load_kw` |
| Centre droit | Jauge | Valeur : `[WAPE Production]` · Min 0, Max 10, cible 5 |
| Bas gauche | Jauge | Valeur : `[PSI Max Global]` · Min 0, Max 8 |
| Bas droit | Carte multi-lignes | `model_name`, `model_stage`, `api_status`, `exported_at` |

---

### Page 2 — MLOps *(à créer)*

> 👉 **Runbook clic par clic complet** (positions X/Y, DAX, formats, dépannage) :
> **[`powerbi-page-mlops-runbook.md`](./powerbi-page-mlops-runbook.md)** — commencer par là.
> Le tableau ci-dessous n'est qu'un résumé de la disposition.

**Insérer → Nouvelle page** → renommer `MLOps`  
Titre : `Prévision & MLOps — LightGBM Campus`

| Zone | Visuel | Champs exacts |
|------|--------|---------------|
| Haut gauche | Graphique en barres groupées | Axe Y : `um6p_model_comparison[model]` · Axe X : `um6p_model_comparison[WAPE_%]` · Tri croissant |
| Haut droit | Tableau | Colonnes : `model`, `WAPE_%`, `RMSE`, `MAE`, `R2` |
| Centre | Graphique en courbes | X : `um6p_gold_sample[event_ts]` · Y : `campus_load_kw`, `load_lag_1h`, `rolling_mean_24h` |
| Bas gauche | Tableau | `mlflow_runs[run_name]`, `status`, `start_time` |
| Bas droit | Carte ×4 | `[Runs MLflow]`, `[Meilleur WAPE Entraînement]`, `[Meilleur Modèle Nom]`, `[Charge Moyenne kW]` |

Filtre page (optionnel) : segment `event_ts` sur `um6p_gold_sample`.

---

### Page 3 — Drift *(à créer)*

Titre : `Drift & Qualité — PSI Population Stability Index`

| Zone | Visuel | Champs exacts |
|------|--------|---------------|
| Bandeau ×4 | Carte | `[PSI Max Global]`, `[Drift Statut Global]`, `[Drift Fenêtre]`, `[Features Drift Significant]` |
| Gauche | Jauge | `[PSI Max Global]` · zones 0–0,1 / 0,1–0,25 / >0,25 |
| Centre | Graphique en barres | Axe Y : `drift_features[feature]` · Axe X : `drift_features[psi]` · **Filtre visuel** : `feature` n'est pas vide |
| Droite | Tableau | `feature`, `psi`, `status`, `n_samples` · filtre feature non vide |
| Bas | Graphique en aires | X : `event_ts` · Y : `temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h` |

Textbox jury : *PSI > 0,25 = dérive significative. Valeur ~7 attendue pendant replay IoT (fenêtre 500).*

---

### Page 4 — IoT *(à créer)*

Titre : `Anomalies & IoT — Isolation Forest + Télémétrie`

| Zone | Visuel | Champs exacts |
|------|--------|---------------|
| Bandeau ×5 | Carte | `[Anomalies Count]`, `[Anomaly Rate Pct]`, `[Prédictions Total]`, `[Anomaly Checks Total]`, `[Latence Anomalie Moy ms]` |
| Gauche (60 %) | Nuage de points | X : `event_ts` · Y : `campus_load_kw` · Taille : `rolling_std_24h` · Couleur : `temperature_c` |
| Droite (40 %) | Carte ×2 | `[Mean Load Normal]`, `[Mean Load Anomaly]` |
| Bas | Graphique en barres | Axe X : `api_prometheus_metrics[metric_name]` · Axe Y : `value` · Filtre : `predictions_total`, `anomaly_checks_total`, `anomaly_predictions_total` |

Images (Insérer → Image) depuis `docs/report-screenshots/` :
- `10-emqx-dashboard.png`, `04-kafka-ui.png`, `08-horizonx-dashboard.png`

---

## 7. Enregistrer correctement

1. **Fichier → Enregistrer sous** → `campus_energy_JURY_MANUAL.pbix` (nouveau nom — ne pas écraser CLEAN)
2. Ne pas renommer en `.pbix.pbix`
3. **Fichier → Exporter → PDF** (backup offline jury)
4. Committer uniquement : `campus_energy_CLEAN.pbix`, `campus_energy_JURY_MANUAL.pbix` (si validé), les CSV dans `data/powerbi_exports/`, ce guide

---

## 8. Cycle refresh avant soutenance

```powershell
# 1. Stack UP
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
make stack-up

# 2. Export CSV
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/export_powerbi_data.py

# 3. Dans Desktop : Accueil → Actualiser
```

Checklist :
- [ ] `export_manifest.json` → tous `"success": true`
- [ ] Page Executive : WAPE **2,07 %**
- [ ] Page Drift : PSI max **~6,97**
- [ ] Page IoT : **140** anomalies
- [ ] Relations MLflow actives

---

## 9. Option avancée — Projet PBIP *(génération par script, SÛRE)*

> ✅ **Mise à jour** : le PBIP natif (PBIR + TMDL) est du **texte**, pas un `.pbix`.
> Le générer par script ne viole donc pas la règle anti-repack — c'est **Desktop**
> qui produit le `.pbix` via *Enregistrer sous*.
> La page MLOps est déjà générée : `python scripts/build_mlops_page.py`.
> Guide : **[`powerbi-pbip-programmatic.md`](./powerbi-pbip-programmatic.md)**.
>
> Le « sans garantie » ci-dessous concerne uniquement `pbi-tools compile` vers
> `.pbix` — qui reste **interdit**.

Chemin : `powerbi/campus_energy/campus_energy.pbip`

```
powerbi/campus_energy/
├── campus_energy.pbip      ← pointer Desktop ici
├── Model/                  ← TMDL (tables, KPIs.tmdl, relations)
├── Report/sections/        ← 4 pages (Executive, MLOps, Drift, IoT)
└── StaticResources/        ← thème UM6P
```

**Ouverture** : Power BI Desktop → **Fichier → Ouvrir** → sélectionner `campus_energy.pbip` (pas le dossier).

**Avantages** : source Git lisible, 21 mesures DAX déjà dans `Model/tables/KPIs.tmdl`, 4 pages pré-définies.

**Risques connus** :
- `pbi-tools compile` vers PBIX échoue sur Desktop 2.155 (voir `docs/powerbi-toolchain.md`)
- Les chemins CSV dans TMDL peuvent pointer vers des chemins absolus à corriger dans Power Query
- Si Desktop affiche « corrupted », **abandonner PBIP** et suivre ce guide SAFE depuis `campus_energy_CLEAN.pbix`

**Workflow PBIP safe** :
1. Ouvrir `campus_energy.pbip` dans Desktop
2. Corriger les sources CSV → `data/powerbi_exports/`
3. Actualiser, vérifier visuels
4. **Enregistrer sous** un nouveau `.pbix` via Desktop (pas via script)

---

## 10. Dépannage

| Symptôme | Cause | Action |
|----------|-------|--------|
| « encrypted or corrupted » | .pbix modifié par script | Utiliser `campus_energy_CLEAN.pbix` |
| WAPE blank | CSV stale ou mesure absente | Re-exporter + `[WAPE Production]` = `MAX(wape_pct)` |
| PSI blank | Ligne globale filtrée | Mesure `[PSI Max Global]` filtre `feature` vide |
| Relation refusée | Types incohérents | `experiment_id` entier des deux côtés |
| PBIP n'ouvre pas | Version Desktop / TMDL | Fallback CLEAN + build manuel |

---

## 11. Références

| Ressource | Chemin |
|-----------|--------|
| Mesures DAX (copier-coller) | `docs/powerbi-kpi-measures.dax` |
| Guide détaillé original | `docs/powerbi-build-guide.md` |
| Spec pages 2–4 (JSON) | `docs/powerbi-pages-2-3-4.json` |
| Export données | `scripts/export_powerbi_data.py` |
| Captures jury | `docs/report-screenshots/` |
| Toolchain (pbi-tools — ne pas utiliser pour livrable) | `docs/powerbi-toolchain.md` |

*CAMPUS Ω — UM6P Benguerir — workflow SAFE manuel Desktop.*

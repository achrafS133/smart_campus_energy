# Ajouter les 3 pages manuellement (5 min)

> **Quand utiliser ce guide** : si `campus_energy_FIXED.pbix` ne s’ouvre pas dans Power BI Desktop, ou si vous préférez partir du backup 1 page garanti.

**Fichier de départ** : `campus_energy_backup.pbix` (1 page Executive, 8 CSV, 6 mesures KPIs)

---

## Étape 1 — Ouvrir le backup (30 s)

1. Double-cliquer **`campus_energy_backup.pbix`**
2. Vérifier la page **Executive** (WAPE ~2,07 %, Anomalies 140, PSI ~6,97)

---

## Étape 2 — Page MLOps (2 min)

1. **Accueil** → **Nouvelle page** → renommer l’onglet **MLOps**
2. **Insérer** → **Zone de texte** → titre : `Prévision & MLOps — LightGBM Campus`
3. **Graphique à barres empilées** :
   - Axe Y : `um6p_model_comparison` → **model**
   - Axe X : `um6p_model_comparison` → **WAPE_%** (Somme)
4. **Table** :
   - Colonnes : `model`, `WAPE_%`, `RMSE`, `MAE`, `R2` (table `um6p_model_comparison`)
5. **Carte** × 4 — glisser ces mesures depuis **KPIs** (après étape 5) :
   - Runs MLflow · Meilleur WAPE Entraînement · Meilleur Modèle Nom · Charge Moyenne kW

---

## Étape 3 — Page Drift (1 min)

1. **Nouvelle page** → **Drift**
2. Titre : `Drift & Qualité — PSI Population Stability Index`
3. **Carte** × 4 :
   - PSI Max Global *(déjà créée)* · Drift Statut Global · Drift Fenêtre · Features Drift Significant
4. **Graphique à barres** :
   - Y : `drift_features` → **feature**
   - X : **psi** (Somme)
   - Filtre visuel : **feature** n’est pas vide
5. **Table** : `feature`, `psi`, `status`, `n_samples`

---

## Étape 4 — Page IoT (1 min)

1. **Nouvelle page** → **IoT**
2. Titre : `Anomalies & IoT — Isolation Forest + Télémétrie`
3. **Carte** × 5 :
   - Anomalies Count *(déjà créée)* · Anomaly Rate Pct · Prédictions Total · Anomaly Checks Total · Latence Anomalie Moy ms
4. **Nuage de points** :
   - Axe X : `um6p_gold_sample` → **event_ts**
   - Axe Y : **campus_load_kw**
5. **Carte** × 2 : Mean Load Normal · Mean Load Anomaly

---

## Étape 5 — Mesures DAX manquantes (2 min)

Les 6 mesures Executive existent déjà. Coller **15 mesures** marquées `[+ À AJOUTER]` dans [`powerbi-kpi-measures.dax`](./powerbi-kpi-measures.dax) :

1. Panneau **Données** → table **KPIs** → **Nouvelle mesure**
2. Coller une mesure à la fois (ordre : `Anomaly Rate` et `Meilleur Modèle WAPE` d’abord — dépendances)
3. **Ctrl+S** pour enregistrer

| Mesure | Page |
|--------|------|
| Anomaly Rate, Meilleur Modèle WAPE | (dépendances) |
| Runs MLflow, Meilleur WAPE Entraînement, Meilleur Modèle Nom, Charge Moyenne kW | MLOps |
| Drift Statut Global, Drift Fenêtre, Features Drift Significant | Drift |
| Anomaly Rate Pct, Prédictions Total, Anomaly Checks Total, Latence Anomalie Moy ms, Mean Load Normal, Mean Load Anomaly | IoT |

> **Ne pas recréer** : WAPE Production, RMSE Production, R2 Production, Charge Actuelle kW, Anomalies Count, PSI Max Global.

---

## Étape 6 — Enregistrer

**Fichier** → **Enregistrer sous** → `campus_energy_FIXED.pbix`

---

## Référence rapide — tables disponibles

| Table | Usage |
|-------|-------|
| `um6p_model_comparison` | Barres + table MLOps |
| `drift_features` | Barres + table Drift |
| `um6p_gold_sample` | Nuage de points IoT |
| `KPIs` | Cartes KPI (mesures DAX) |
| `model_metrics_summary` | Source des mesures Executive |
| `mlflow_runs`, `mlflow_run_metrics` | Mesures Runs MLflow, etc. |

Spec détaillée des visuels : [`powerbi-pages-2-3-4.json`](./powerbi-pages-2-3-4.json)

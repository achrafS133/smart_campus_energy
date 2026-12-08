# Power BI — Runbook page **MLOps** (clic par clic)

> Première page à construire après Executive. Session Desktop ~45 min.  
> Fichier : **`campus_energy_CLEAN.pbix`** uniquement — jamais d'édition script du `.pbix`.  
> Thème / couleurs : [`powerbi-theme-apply.md`](./powerbi-theme-apply.md) (source de vérité).  
> Plan d'ensemble des 4 pages : [`powerbi-manual-build-SAFE.md`](./powerbi-manual-build-SAFE.md).

**Résultat visé** : 1 bandeau de 4 cartes + comparatif 8 modèles (barres + tableau)
+ série de charge campus + matrice des runs MLflow.

---

## 0. Pré-vol (5 min)

| # | Action | Vérification |
|---|--------|--------------|
| 1 | Ouvrir `C:\Users\MSI\Desktop\PFE_IDEA\campus_energy_CLEAN.pbix` | La page *Executive Summary* s'affiche |
| 2 | **Accueil → Actualiser** | Aucune erreur de requête |
| 3 | Volet **Données** : vérifier les 8 tables | `mlflow_experiments`, `mlflow_runs`, `mlflow_run_metrics`, `model_metrics_summary`, `um6p_model_comparison`, `drift_features`, `um6p_gold_sample`, `api_prometheus_metrics` |
| 4 | **Affichage → Thèmes → Parcourir** → `docs/powerbi-theme-campus-omega.json` | Cartes blanches, titres navy |

### 0.1 Relation obligatoire pour cette page

La matrice des runs (§5) ne fonctionne **que** si cette relation existe.

1. Ruban gauche → icône **Modèle** (3ᵉ icône)
2. Chercher `mlflow_runs` et `mlflow_run_metrics`
3. S'il n'y a pas de trait entre les deux : glisser `mlflow_runs[run_id]`
   sur `mlflow_run_metrics[run_id]`
4. Double-cliquer la relation → vérifier :
   - Cardinalité : **Un à plusieurs (1:*)** — `mlflow_runs` côté 1
   - Direction du filtre : **Unique**
   - ☑ Rendre cette relation active

> ⚠️ Power BI propose souvent une auto-relation sur `experiment_id` ou `run_name`
> (colonnes dupliquées dans les deux tables). **Refuser** — garder `run_id` seul,
> sinon la matrice double les lignes.

### 0.2 Type de `event_ts` (nécessaire pour la courbe §4)

Les valeurs sont au format `2025-12-11 04:00:00+00:00` — **avec fuseau**.

1. **Accueil → Transformer les données** (Power Query)
2. Requête `um6p_gold_sample` → colonne `event_ts`
3. Menu du type (icône à gauche du nom) → **Date/Heure/Fuseau horaire**
4. *(optionnel, plus propre)* clic droit sur `event_ts` → **Transformer → Heure locale**
   ou **Supprimer le fuseau horaire**
5. **Accueil → Fermer et appliquer**

> Si `event_ts` reste en **Texte**, la courbe s'affichera en catégories désordonnées.
> Si vous forcez **Date/Heure** brut, le suffixe `+00:00` provoque des `Error`.

---

## 1. Créer la page et le fond (3 min)

1. En bas de l'écran, bouton **+** (Nouvelle page)
2. Clic droit sur l'onglet → **Renommer la page** → `MLOps`
3. Clic dans le **vide du canevas**
4. Volet **Format de la page** → **Taille du canevas** → **16:9** (1280 × 720)
5. **Arrière-plan du canevas** :
   - **Ajouter une image** → `docs/powerbi-assets/bg-mlops.png`
   - **Ajustement** : `Ajuster`
   - **Transparence** : **88 %**
6. Ne **pas** définir de couleur de page sombre

---

## 2. Bandeau titre + 4 cartes KPI (12 min)

### 2.1 Les 4 mesures (à créer si absentes)

**Modélisation → Nouvelle mesure**, une par une, table cible **`KPIs`**.
Source complète : [`powerbi-kpi-measures.dax`](./powerbi-kpi-measures.dax) §4.4.

```dax
Runs MLflow =
DISTINCTCOUNT(mlflow_runs[run_id])
```

```dax
Meilleur WAPE Entraînement =
CALCULATE(
    MIN(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "WAPE_pct"
)
```

```dax
Meilleur Modèle WAPE =
MIN(um6p_model_comparison[WAPE_%])
```

```dax
Meilleur Modèle Nom =
CALCULATE(
    MIN(um6p_model_comparison[model]),
    um6p_model_comparison[WAPE_%] = [Meilleur Modèle WAPE]
)
```

```dax
Charge Moyenne kW =
AVERAGE(um6p_gold_sample[campus_load_kw])
```

**Formatage** — sélectionner la mesure → **Outils de mesure → Format** :

| Mesure | Format | Valeur attendue |
|--------|--------|-----------------|
| `Runs MLflow` | Nombre entier | **4** |
| `Meilleur WAPE Entraînement` | Personnalisé `0.00 " %"` | **2.07 %** |
| `Meilleur Modèle Nom` | Texte (aucun) | **LightGBM** |
| `Charge Moyenne kW` | Personnalisé `0.0 " kW"` | **~222,6 kW** |

> ⚠️ **Jamais le format « Pourcentage » sur un WAPE** : la valeur 2.066 est déjà en %
> → Power BI afficherait `206,60 %`.

### 2.2 Textboxes titre

**Insérer → Zone de texte** ×2, puis **Format → Général → Propriétés → Position** :

| Élément | Texte | X | Y | L | H | Style |
|---------|-------|---|---|---|---|-------|
| Titre | `Prévision & MLOps — LightGBM Campus` | 24 | 14 | 800 | 40 | Segoe UI Semibold, 24 pt, `#003366` |
| Sous-titre | `8 modèles comparés · champion LightGBM · WAPE 2,07 % · 23 features · MLflow Production` | 24 | 52 | 900 | 24 | Segoe UI, 11 pt, `#5A6A7A` |

### 2.3 Les 4 cartes

Pour chacune : **Insérer → Carte** (visuel *Carte*), déposer la mesure dans **Champs**,
puis **Format → Général → Propriétés → Position** saisir X / Y / L / H.

| # | Mesure | Titre de la carte | X | Y | L | H |
|---|--------|-------------------|---|---|---|---|
| 1 | `[Runs MLflow]` | `Runs MLflow` | 24 | 88 | 296 | 104 |
| 2 | `[Meilleur WAPE Entraînement]` | `Meilleur WAPE` | 336 | 88 | 296 | 104 |
| 3 | `[Meilleur Modèle Nom]` | `Modèle champion` | 648 | 88 | 296 | 104 |
| 4 | `[Charge Moyenne kW]` | `Charge moyenne` | 960 | 88 | 296 | 104 |

Le thème applique déjà : valeur navy 28 pt, libellé `#5A6A7A` 11 pt, bordure teal.
Il reste à activer le titre : **Format → Général → Titre** → *Activé* → saisir le texte.

**Astuce alignement** : sélectionner les 4 cartes (Ctrl+clic) →
ruban **Format → Aligner → Aligner en haut**, puis **Distribuer horizontalement**.

---

## 3. Comparatif des 8 modèles (12 min)

### 3.1 Graphique en barres groupées — WAPE par modèle

1. **Insérer → Graphique en barres groupées**
2. Position : **X 24 · Y 208 · L 616 · H 240**
3. Champs :
   - **Axe Y** : `um6p_model_comparison[model]`
   - **Axe X** : `um6p_model_comparison[WAPE_%]` → clic sur la flèche du champ →
     **Ne pas résumer** (sinon *Somme*, trompeur même si le résultat est identique ici)
4. **Tri** : « … » (coin haut droit du visuel) → **Trier l'axe → WAPE_%** → **Croissant**
   → LightGBM (2,066) en haut, Baseline (3,185) en bas
5. **Format → Général → Titre** : `WAPE % par modèle — 8 candidats`
6. **Format → Axe X** → **Titre** : *Désactivé* (le titre du visuel suffit)
7. **Format → Étiquettes de données** : *Activé* · 9 pt · `#1A1A1A`

**Mettre le champion en évidence** (recommandé) — créer la mesure :

```dax
Couleur Barre Modèle =
IF(
    SELECTEDVALUE(um6p_model_comparison[model]) = "LightGBM",
    "#0096A0",
    "#003366"
)
```

Puis **Format → Barres → Couleur → fx** (icône) → *Style de mise en forme* :
**Valeur du champ** → *En fonction du champ* : `[Couleur Barre Modèle]` → **OK**.
→ LightGBM en teal, les 7 autres en navy.

### 3.2 Tableau détaillé

1. **Insérer → Table**
2. Position : **X 656 · Y 208 · L 600 · H 240**
3. Colonnes, dans cet ordre : `model`, `WAPE_%`, `RMSE`, `MAE`, `R2`
4. Pour chaque colonne numérique : flèche du champ → **Ne pas résumer**
5. Cliquer l'en-tête `WAPE_%` pour trier **croissant**
6. **Format → Général → Titre** : `Comparatif modèles — jeu de test`
7. Le thème gère déjà en-têtes navy sur blanc

**Valeurs attendues (ligne 1)** : `LightGBM · 2,066 · 6,529 · 4,848 · 0,9603`
— identiques à `[WAPE Production]` de la page Executive, c'est le contrôle croisé.

---

## 4. Courbe de charge campus (8 min)

1. **Insérer → Graphique en courbes**
2. Position : **X 24 · Y 464 · L 616 · H 232**
3. Champs :
   - **Axe X** : `um6p_gold_sample[event_ts]`
     → ⚠️ flèche du champ → choisir **`event_ts`** et **non** *Hiérarchie de dates*
   - **Axe Y** : `campus_load_kw`, puis `rolling_mean_24h`
     → pour chacun : flèche → **Ne pas résumer**
4. **Format → Axe X** → **Type** : **Continu**
5. **Format → Lignes** → couleurs : `campus_load_kw` = `#003366`,
   `rolling_mean_24h` = `#0096A0` · épaisseur 2 px · **Lissage** désactivé
6. **Format → Général → Titre** : `Charge campus — 500 h (Gold, post 2024-05-15)`
7. **Format → Légende** : *Activé*, position **Haut centre**

> `load_lag_1h` peut être ajouté en 3ᵉ série (`#40B4C8`) mais il se superpose
> presque exactement à `campus_load_kw` — à réserver à la page Drift.

---

## 5. Matrice des runs MLflow (8 min)

Nécessite la relation `run_id` du §0.1.

1. **Insérer → Matrice**
2. Position : **X 656 · Y 464 · L 600 · H 232**
3. Champs :
   - **Lignes** : `mlflow_runs[run_name]`
   - **Colonnes** : `mlflow_run_metrics[metric_key]`
   - **Valeurs** : `mlflow_run_metrics[metric_value]` → flèche → **Maximum**
4. Filtrer les métriques : volet **Filtres** → *Filtres sur ce visuel* →
   déposer `mlflow_run_metrics[metric_key]` → **Filtrage de base** → cocher
   `WAPE_pct`, `RMSE`, `MAE`, `R2`
5. **Format → Sous-totaux** → *Totaux de ligne* et *Totaux de colonne* : **Désactivés**
   (une moyenne de WAPE et de R² n'a aucun sens)
6. **Format → Général → Titre** : `Runs MLflow — expérience UM6P-Campus-Energy`

**Résultat attendu** — 3 lignes remplies sur 4 :

| run_name | WAPE_pct | RMSE | MAE | R2 |
|----------|----------|------|-----|-----|
| `um6p-lightgbm-campus-register` | 2,066 | 6,529 | 4,848 | 0,9603 |
| `um6p-xgboost-campus-register` | 2,13 | 6,754 | 4,999 | 0,9575 |
| `UM6P-Baseline-lag1h` | 3,185 | 10,653 | 7,475 | 0,8943 |
| `um6p-anomaly-if-register` | *(vide)* | *(vide)* | *(vide)* | *(vide)* |

> La ligne vide est **normale** : le run Isolation Forest loggue `n_anomalies`,
> `anomaly_rate`, `mean_load_normal/anomaly` — pas de métriques de régression.
> Elle est exploitée sur la page IoT. Pour la masquer ici, ajouter au filtre visuel
> `run_name` **n'est pas** `um6p-anomaly-if-register`.

---

## 6. Finition et contrôle (5 min)

- [ ] Sélectionner tous les visuels (Ctrl+A) → vérifier qu'aucun ne dépasse le canevas
- [ ] **Affichage → Quadrillage** + **Aligner sur la grille** pour les retouches
- [ ] Onglet de page nommé **`MLOps`**, placé juste après *Executive Summary*
      (glisser-déposer l'onglet)
- [ ] Carte 2 affiche **2.07 %** — et non `206,60 %` ni `2,066`
- [ ] Carte 3 affiche **LightGBM**
- [ ] Barres triées croissant, LightGBM en teal en haut
- [ ] Courbe en ordre chronologique (pas de zigzag → sinon `event_ts` est en Texte)
- [ ] Matrice : 3 lignes de métriques renseignées
- [ ] Aucune couleur `#1a1a2e` / `#2ECC71` / `#E74C3C`

**Enregistrer** : **Fichier → Enregistrer sous** →
`C:\Users\MSI\Desktop\PFE_IDEA\campus_energy_JURY_MANUAL.pbix`

> Garder `campus_energy_CLEAN.pbix` intact. À partir d'ici, continuer dans
> `campus_energy_JURY_MANUAL.pbix` pour les pages Drift et IoT.

**Capture jury** : `docs/report-screenshots/13-powerbi-mlops.png`
(Windows `Win+Shift+S`, cadrer le canevas seul, sans le ruban Desktop).

---

## 7. Dépannage

| Symptôme | Cause | Correctif |
|----------|-------|-----------|
| Carte WAPE = `206,60 %` | Format *Pourcentage* appliqué | Format **Personnalisé** `0.00 " %"` |
| Carte WAPE = `2,066` | Aucun format | Idem ci-dessus |
| Matrice vide / valeurs identiques partout | Relation `run_id` absente ou inactive | §0.1 |
| Matrice avec lignes dupliquées | Relation créée sur `experiment_id` ou `run_name` | Supprimer, recréer sur `run_id` |
| Courbe en zigzag / axe désordonné | `event_ts` typé **Texte** | §0.2 |
| `event_ts` plein de `Error` | Typé **Date/Heure** au lieu de **Date/Heure/Fuseau** | §0.2 |
| Axe X affiche Année/Trimestre/Mois | Hiérarchie de dates active | Flèche du champ → `event_ts` |
| Barres toutes navy après le fx | Mesure renvoyant `BLANK()` | Utiliser `SELECTEDVALUE`, pas `MAX` |
| `Meilleur Modèle Nom` vide | `[Meilleur Modèle WAPE]` non créée | Créer les mesures dans l'ordre du §2.1 |
| Fond de page bleu, cartes noyées | Transparence à 75 % | Passer à **88 %** |

---

*CAMPUS Ω — UM6P Benguerir · runbook manuel Desktop, aucune édition script du `.pbix`.*

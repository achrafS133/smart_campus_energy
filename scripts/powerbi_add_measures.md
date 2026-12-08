# Ajouter les mesures DAX manquantes — campus_energy_v2.pbix

Les pages **MLOps**, **Drift** et **IoT** référencent des mesures dans la table **`KPIs`**.  
Vous avez déjà **6 mesures** sur **Executive** ; il en manque **15** pour que toutes les cartes s'affichent sans erreur « Can't find measure ».

---

## Option A — Script automatique (recommandé, ~10 s)

Prérequis : `pip install pbix-mcp`

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/inject_powerbi_measures.py
```

- Crée une sauvegarde `campus_energy_v2.pbix.pre-measures-backup`
- Injecte les mesures manquantes dans le binaire `DataModel`
- **État actuel (2026-08-05)** : injection réussie — **21 mesures** dans `KPIs` (6 Executive + 15 pages MLOps/Drift/IoT). Relancer le script est idempotent (dry-run si rien à ajouter).

Dry-run :

```powershell
python scripts/inject_powerbi_measures.py --dry-run
python scripts/_inspect_pbix_measures.py
```

---

## Option B — Copier-coller dans Power BI Desktop (~5 min)

1. Ouvrir **`campus_energy_v2.pbix`**
2. Panneau **Données** → cliquer la table **`KPIs`**
3. Ruban **Modélisation** → **Nouvelle mesure**
4. Coller **une mesure à la fois** depuis [`docs/powerbi-kpi-measures.dax`](../docs/powerbi-kpi-measures.dax)  
   (sections marquées **`[+ À AJOUTER]`** uniquement)
5. **Enregistrer** (Ctrl+S)

### Mesures à coller (ordre suggéré — dépendances d'abord)

| # | Mesure | Page |
|---|--------|------|
| 1 | `Anomaly Rate` | IoT (requise par Anomaly Rate Pct) |
| 2 | `Meilleur Modèle WAPE` | MLOps (requise par Meilleur Modèle Nom) |
| 3 | `Runs MLflow` | MLOps |
| 4 | `Meilleur WAPE Entraînement` | MLOps |
| 5 | `Meilleur Modèle Nom` | MLOps |
| 6 | `Charge Moyenne kW` | MLOps |
| 7 | `Drift Statut Global` | Drift |
| 8 | `Drift Fenêtre` | Drift |
| 9 | `Features Drift Significant` | Drift |
| 10 | `Anomaly Rate Pct` | IoT |
| 11 | `Prédictions Total` | IoT |
| 12 | `Anomaly Checks Total` | IoT |
| 13 | `Latence Anomalie Moy ms` | IoT |
| 14 | `Mean Load Normal` | IoT |
| 15 | `Mean Load Anomaly` | IoT |

> **PSI Max Global**, **Anomalies Count**, etc. sont déjà créés (Executive) — ne pas recréer.

---

## Déjà présentes (6) — ne pas dupliquer

| Mesure | Valeur attendue |
|--------|-----------------|
| WAPE Production | ~2,07 % |
| RMSE Production | ~6,5 kW |
| R2 Production | ~0,96 |
| Charge Actuelle kW | ~211 kW |
| Anomalies Count | 140 |
| PSI Max Global | ~6,97 |

Vérification rapide dans Desktop : **Modélisation** → **Gérer les mesures** (table KPIs) ou voir le nombre de mesures dans le volet Données.

---

## Formatage recommandé (après création)

| Mesure | Format |
|--------|--------|
| WAPE Production, Meilleur WAPE Entraînement, Anomaly Rate Pct | Pourcentage, 2 décimales |
| PSI Max Global | Nombre décimal, 2 décimales |
| RMSE Production, charges kW, latence ms | Nombre, 1 décimale |
| R2 Production | Nombre, 4 décimales |
| Compteurs (Runs, Prédictions, etc.) | Nombre entier |

---

## Validation

1. Page **Executive** : 6 cartes avec valeurs (pas d'icône d'erreur)
2. Page **MLOps** : 4 cartes bas (Runs, WAPE, modèle, charge moyenne)
3. Page **Drift** : 4 cartes (PSI, statut, fenêtre, features significant)
4. Page **IoT** : 7 cartes (anomalies, taux, prometheus, latence, loads)

Script de contrôle :

```powershell
python scripts/_inspect_pbix_measures.py
```

Après injection réussie : **21 mesures** dans la table KPIs (6 + 15).

---

## Dépannage

| Erreur | Action |
|--------|--------|
| « Can't find measure » | Mesure absente → Option A ou B |
| Carte vide (pas d'erreur) | **Accueil → Actualiser** ; vérifier CSV dans `data/powerbi_exports/` |
| Doublon de nom | Ne recréez pas une mesure `[✓ DÉJÀ CRÉÉ]` |
| `inject_powerbi_measures.py` échoue | Utiliser Option B ; fichier DAX complet dans `docs/powerbi-kpi-measures.dax` |

Références : [`powerbi-build-guide.md`](../docs/powerbi-build-guide.md) §4 · [`build_powerbi_report.py`](build_powerbi_report.py)

# Power BI — Smart Campus Energy

Dossier central pour le rapport Power BI Desktop, les exports PNG et la connexion PostgreSQL (DirectQuery).

## Structure

```
deliverables/powerbi/
├── README.md                      ← ce fichier
├── connection.example.env         ← modèle de connexion PostgreSQL
├── Smart_Campus_Energy.pbix       ← rapport Power BI Desktop (à placer ici)
└── exports/                       ← captures PNG (rapport, mémoire, soutenance)
    ├── powerbi_overview.png       ← Vue 1 — campus
    ├── powerbi_rooms.png          ← Vue 1 — bâtiment GU
    ├── powerbi_detail.png          ← Vue 1 — bâtiment Sciences
    ├── powerbi_forecast_24h.png    ← Vue 2 — prévisions
    ├── powerbi_optimization_actions.png  ← Vue 3 — règles Gold
    └── powerbi_cost_mad.png        ← Vue 4 — coûts MAD
```

Les mêmes PNG sont copiés automatiquement vers `assets/screenshots/` pour le rapport LaTeX.

---

## 1. Charger les données (PostgreSQL)

Depuis la racine du monorepo :

```powershell
cd apps\iot-edge

# Démarrer PostgreSQL sur le port 5433 (Docker ou instance locale)
python -m src.analytics.load_to_postgres `
  --host localhost --port 5433 `
  --dbname smartcampus --user campus --password campus `
  --start-date 2016-01-01 --max-steps 17544

python -m src.analytics.verify
```

### Schéma en étoile

| Table | Rôle |
|-------|------|
| `fact_readings` | Mesures horaires (puissance, température, anomalies…) |
| `dim_building` | Bâtiments campus |
| `dim_room` | Salles |
| `dim_date` | Calendrier (time intelligence Power BI) |

Script source : `apps/iot-edge/src/analytics/load_to_postgres.py`

---

## 2. Créer / ouvrir le rapport Power BI Desktop

1. Installer [Power BI Desktop](https://powerbi.microsoft.com/desktop/).
2. **Obtenir des données** → **PostgreSQL**.
3. Serveur : `localhost:5433` · Base : `smartcampus`.
4. Mode : **DirectQuery** (données temps réel depuis PostgreSQL).
5. Importer les 4 tables : `fact_readings`, `dim_building`, `dim_room`, `dim_date`.
6. Enregistrer le fichier ici :

   ```
   deliverables/powerbi/Smart_Campus_Energy.pbix
   ```

---

## 3. Quatre vues métier (pages du rapport)

| Page | Nom | Contenu |
|------|-----|---------|
| **Vue 1** | Consommation & anomalies | KPI campus, courbe puissance, slicer bâtiment, drill-down salles |
| **Vue 2** | Prévisions 24h / 7j | Réel vs prédit XGBoost, bande ±1σ, MAPE |
| **Vue 3** | Actions d'optimisation | Table règles Gold (CRITIQUE / PRÉVENTIF / SURVEILLANCE) |
| **Vue 4** | Impact coût (MAD) | Budget annuel, économie 8 %, barres mensuelles — aligné sur `economic_study_mad.json` |

Référence texte : `platform/memoire/chapters/08_analytics.tex` (section Power BI).

---

## 4. Exporter des captures pour le rapport

### Option A — Exports réels (recommandé pour la soutenance)

Dans Power BI Desktop, pour chaque page :

1. **Fichier** → **Exporter** → **Exporter au format PNG** (ou capture plein écran).
2. Renommer selon le tableau ci-dessus.
3. Copier dans `deliverables/powerbi/exports/`.
4. Lancer la synchronisation :

   ```powershell
   .\scripts\sync_powerbi_exports.ps1
   ```

### Option B — Maquettes Python (déjà disponibles)

En attendant un vrai `.pbix` :

```powershell
python scripts\generate_powerbi_dashboard_views.py
```

Génère les 6 PNG dans `exports/` et les copie vers `assets/screenshots/`.

---

## 5. Recompiler le rapport d'avancement

```powershell
cd deliverables\reports
pdflatex -interaction=nonstopmode rapport_avancement.tex
pdflatex -interaction=nonstopmode rapport_avancement.tex
```

PDF : `deliverables/reports/rapport_avancement.pdf`

---

## Connexion rapide

| Paramètre | Valeur |
|-----------|--------|
| Hôte | `localhost` |
| Port | `5433` |
| Base | `smartcampus` |
| Utilisateur | `campus` |
| Mot de passe | `campus` |
| Mode PBI | DirectQuery |

---

## Fichiers liés dans le monorepo

| Chemin | Description |
|--------|-------------|
| `scripts/generate_powerbi_dashboard_views.py` | Générateur de maquettes PNG |
| `scripts/sync_powerbi_exports.ps1` | Copie `exports/` → `assets/screenshots/` |
| `deliverables/reports/rapport_avancement.tex` | Section Power BI du rapport |
| `deliverables/reports/economic_study_mad.json` | Chiffres Vue 4 (MAD) |

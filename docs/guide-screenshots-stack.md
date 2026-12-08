# Guide — démarrer la stack & capturer les screenshots (rapport PFE)

Cheat sheet pour relancer la stack locale **CAMPUS Ω** et refaire des captures professionnelles des UIs (Grafana, MLflow, MinIO, etc.).

**Credentials ci-dessous = défauts documentés dans docker-compose (démo locale uniquement).**  
Ne pas y mettre de secrets réels depuis `.env`.

---

## 1. Prérequis

1. **Docker Desktop** démarré (icône baleine verte).
2. PowerShell depuis la racine du repo : `C:\Users\MSI\Desktop\PFE_IDEA`
3. Python 3.11+ sur le PATH (API locale + Playwright).
4. Node.js pour le Command Center (`npm run dev`).

Vérifier Docker :

```powershell
docker info
```

Si le daemon ne répond pas :

```powershell
Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
# attendre ~30–90 s puis relancer `docker info`
```

---

## 2. Démarrer toute la stack

### Option A — script jury (recommandé)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
powershell -File scripts\start_demo.ps1 -LocalApi
```

Cela démarre Kafka / MLflow / Grafana / Prometheus, EMQX, API locale, HorizonX, Brain, Command Center.

### Option B — commandes manuelles (plus de contrôle)

```powershell
# MLOps core (ml-api)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
docker compose up -d zookeeper kafka kafka-ui mlflow prometheus grafana
# ou : .\start_local_stack.ps1

# IoT + MinIO
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose up -d emqx redis minio

# API FastAPI locale (LightGBM)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
.\start_api_local.ps1

# HorizonX (MQTT live)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
python scripts\mqtt_live_dashboard.py

# Brain
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\brain
.\scripts\start.ps1

# Command Center
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\command-center
# pointe vers l'API locale :
Set-Content .env.local "VITE_ML_API_URL=http://localhost:8000"
npm run dev
```

Attendre que les health checks passent (~1–2 min).

---

## 3. URLs + credentials (démo)

| Service | URL | Login (compose defaults) | Page à capturer |
|---------|-----|--------------------------|-----------------|
| MLflow | http://localhost:5000 | — | Expérience **UM6P-Campus-Energy** (runs) |
| Grafana login | http://localhost:3000/login | — | Écran « Welcome to Grafana » |
| Grafana campus | http://localhost:3000/d/smart-eng-api/… | `admin` / `smarteng123` | Dashboard **Smart-Eng UM6P - Forecast & Anomaly** |
| Prometheus | http://localhost:9090/targets | — | Targets UP (`prometheus`, `smart-eng-api`) |
| Kafka UI | http://localhost:8080 | — | Dashboard cluster **local** (ou Topics) |
| MinIO console | http://localhost:9001 | `minioadmin` / `minioadmin` | Object Browser (ack licence AGPL si modal) |
| ML API Swagger | http://localhost:8000/docs | — | OpenAPI Smart-Eng |
| Brain | http://localhost:8091 | — | Campus Energy Advisor |
| HorizonX | http://localhost:8888/dashboard.html | — | Energy Command (LIVE) |
| Command Center | http://localhost:5173 | — | Executive Dashboard |
| EMQX | http://localhost:18083 | `admin` / `public` | Cluster Overview (Skip password change) |

Fichiers cibles : `docs/report-screenshots/01-…` → `11-….png`  
Copie LaTeX : `latex_report/figures/` (mêmes noms).

---

## 4. Recapture automatique (Playwright)

Script : `scripts/capture_report_screenshots.py`  
Utilise **Chrome système** (channel `chrome`), viewport 1440×900.

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
# stack déjà UP
python scripts\capture_report_screenshots.py
```

Le script :

- se connecte à Grafana / MinIO / EMQX (credentials démo) ;
- ignore la modale licence MinIO ;
- Skip le changement de mot de passe EMQX ;
- écrit dans `docs/report-screenshots/` et copie vers `latex_report/figures/`.

Pour un replay MQTT plus « vivant » sur HorizonX :

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
powershell -File scripts\demo_one_day_um6p.ps1
```

---

## 5. Checklist manuelle (si capture à la main)

1. Fenêtre navigateur **plein écran** / Desktop layout (pas mobile).
2. Se connecter (Grafana, MinIO, EMQX) avant la capture.
3. MLflow → cliquer **UM6P-Campus-Energy** (pas Default vide).
4. Grafana → dashboard `smart-eng-api` après login.
5. MinIO → Acknowledge licence → bucket `smart-eng-raw` / `smart-eng-delta`.
6. EMQX → Skip « Change Password » → Cluster Overview.
7. Enregistrer / remplacer les PNG dans `docs/report-screenshots/`.

---

## 6. Recompiler le rapport LaTeX

Après remplacement des figures :

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\latex_report

# sync figures (si capture hors script)
Copy-Item ..\docs\report-screenshots\0*.png,..\docs\report-screenshots\1[0-5]-*.png .\figures\ -Force

pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

PDF : `latex_report/main.pdf`.

Voir aussi `latex_report/README.md`.

---

## 7. Arrêt

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
docker compose stop

cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose stop emqx redis minio
```

Fermer les fenêtres PowerShell API / Brain / HorizonX / Vite, ou `Ctrl+C` dans chaque terminal.

---

## 8. Dépannage rapide

| Symptôme | Action |
|----------|--------|
| `docker` pipe error | Démarrer Docker Desktop, attendre |
| Port 8080 busy | `docker ps` → kafka-ui déjà UP, ou stopper le conflit |
| API `Router.on_startup` / Starlette | FastAPI 0.110 + Starlette 1.x incompatible → `pip install "starlette>=0.36.3,<0.38"` (démo) ou venv projet |
| Grafana panels vides | API `:8000` UP + Prometheus scrapes `smart-eng-api` UP |
| HorizonX plat | Lancer `demo_one_day_um6p.ps1` après le dashboard |
| MinIO modal licence | Cliquer **Acknowledge** avant screenshot |

---

*Dernière mise à jour : captures stack 2026-08-05 — voir `docs/report-screenshots/README.md`.*

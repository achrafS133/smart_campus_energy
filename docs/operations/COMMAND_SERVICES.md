# Commandes — lancer les services (PFE Smart Campus Energy)

Référence rapide pour démarrer, vérifier et arrêter tous les services du projet.  
Racine du dépôt : `C:\Users\MSI\Desktop\PFE_IDEA`

---

## Démarrage recommandé (soutenance / démo jury)

Ordre conseillé — **ne pas lancer la stack IoT complète en même temps que Smart-Eng** (conflits de ports).

```powershell
# Terminal 1 — Smart-Eng (API LightGBM + MLflow + Kafka + Grafana + Prometheus)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
.\start_local_stack.ps1

# Terminal 2 — Portail Vite (React)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps/command-center
npm install
npm run dev

# Terminal 3 — Chatbot PFE Brain
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\scripts\start.ps1

# Terminal 4 — IoT MQTT + dashboard HorizonX (EMQX uniquement)
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose up -d emqx

cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
python scripts/mqtt_live_dashboard.py
```

**Script tout-en-un (vérifie + démarre EMQX / dashboard) :**

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
powershell -File scripts\demo_live_stack.ps1

# Avec replay 1 jour UM6P (~1 min)
powershell -File scripts\demo_live_stack.ps1 -Replay
```

**Démo IoT complète (replay + dashboard) :**

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
powershell -File scripts\run_soutenance_demo.ps1
```

---

## 1. Smart-Eng — pipeline MLOps (UM6P)

Répertoire de travail : `apps\ml-api`

### Stack locale complète (recommandé)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
.\start_local_stack.ps1
```

- Démarre Docker : Zookeeper, Kafka, Kafka UI, MLflow, Prometheus, Grafana
- Lance l’**API en local** (LightGBM + Isolation Forest + drift PSI) — **pas** le conteneur Docker API
- Entraîne automatiquement si le modèle `.pkl` est absent

Options :

```powershell
.\start_local_stack.ps1 -SkipKafka      # sans Kafka / Kafka UI
.\start_local_stack.ps1 -RebuildApi     # rebuild image Docker API (optionnel)
```

### API seule (sans infra Docker)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
.\start_api_local.ps1

# Autre port si 8000 occupé
.\start_api_local.ps1 -Port 8001
```

### Docker Compose (Linux / WSL / make)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api

docker compose up -d
docker compose ps
docker compose logs -f api
docker compose down
```

Équivalent Makefile (WSL / Git Bash) :

```bash
make stack-up      # workflow.py --step stack-up
make up            # docker compose up -d
make down          # docker compose down
make restart       # recrée le conteneur API
make serve         # uvicorn local hot-reload
```

### MLOps — entraînement & qualité

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api

python workflow.py --step um6p              # entraîne LightGBM + IF + drift baseline
python workflow.py --step um6p-test         # smoke test + gates WAPE
python workflow.py --step register-um6p     # enregistre dans MLflow Production
python workflow.py --step dev-check         # lint + tests (pre-MR)

make dev-check     # ou via Makefile
make train-um6p
make test-um6p
make register-um6p
make lint
make test
make format
```

---

## 2. Portail frontend (Vite + React)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps/command-center
npm install
npm run dev
```

| URL | Description |
|-----|-------------|
| http://localhost:5173 | Portail principal (Vite ; 5174+ si occupé) |
| http://localhost:5173/soutenance | Mode présentation jury |

Build production :

```powershell
npm run build
npm run preview
```

### Portail Next.js alternatif (optionnel)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps/command-center\smart-campus-hub
pnpm install
pnpm dev
```

→ http://localhost:3000

---

## 3. Chatbot PFE Brain

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain

# Première fois
.\scripts\setup.ps1

# Démarrer (port 8091, fallback 8094)
.\scripts\start.ps1

# Arrêter
.\scripts\stop.ps1

# Test API
.\scripts\test-api.ps1
```

Manuel :

```powershell
.\.venv\Scripts\python.exe -m uvicorn pfe_brain.api.main:create_app --factory --host 0.0.0.0 --port 8091
```

→ http://localhost:8091/

---

## 4. IoT — Smart Campus (MQTT, Kafka, Spark…)

Répertoire : `apps\iot-edge`

### EMQX seul (recommandé pour démo avec Smart-Eng)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose up -d emqx
```

### Stack IoT complète (attention conflits de ports)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose pull
docker compose up -d
docker compose ps
docker compose down
```

Makefile :

```bash
cd apps/iot-edge
make run-local    # docker compose up -d
make down
```

### Dashboard MQTT live (HorizonX)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
python scripts/mqtt_live_dashboard.py
```

→ http://localhost:8888/dashboard.html  
→ Health : http://localhost:8888/health

### Replay données 1 jour UM6P

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge
powershell -File scripts\demo_one_day_um6p.ps1
```

---

## 5. Production Cloud Run (GCP)

API déployée (LightGBM + IF + drift) :

| Endpoint | URL |
|----------|-----|
| Swagger | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs |
| Health | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/health?validate=true |
| Predict | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/predict |
| Anomaly | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/anomaly |
| Drift PSI | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/drift |

Test rapide PowerShell :

```powershell
Invoke-RestMethod "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/health?validate=true"
```

---

## 6. URLs & identifiants locaux

| Service | URL | Identifiants |
|---------|-----|--------------|
| **API Smart-Eng** | http://localhost:8000/docs | — |
| **API Health** | http://localhost:8000/health?validate=true | — |
| **Model info** | http://localhost:8000/model-info | — |
| **Drift PSI** | http://localhost:8000/drift | — |
| **MLflow** | http://localhost:5000 | — |
| **Kafka UI** | http://localhost:8080 | — |
| **Grafana** | http://localhost:3000 | `admin` / `smarteng123` |
| **Prometheus** | http://localhost:9090 | — |
| **Portail Vite** | http://localhost:5173 | — |
| **Chatbot** | http://localhost:8091 | clé NVIDIA dans `pfe_brain\.env` |
| **HorizonX IoT** | http://localhost:8888/dashboard.html | — |
| **EMQX Dashboard** | http://localhost:18083 | `admin` / `public` |
| **MQTT broker** | `localhost:1883` | anonyme (local) |
| **MinIO (IoT)** | http://localhost:9001 | `minioadmin` / `minioadmin` |
| **RedisInsight (IoT)** | http://localhost:8002 | — |

Modèle servi en local : **`um6p-lightgbm-campus`** (WAPE test ≈ 2,07 %).

---

## 7. Vérification rapide (health checks)

```powershell
# API locale
Invoke-RestMethod "http://localhost:8000/health?validate=true"
Invoke-RestMethod "http://localhost:8000/model-info"

# Chatbot
Invoke-WebRequest "http://localhost:8091/" -UseBasicParsing

# HorizonX
Invoke-RestMethod "http://127.0.0.1:8888/health"

# Portail Vite
Invoke-WebRequest "http://localhost:5173/" -UseBasicParsing

# Vérification globale démo
cd C:\Users\MSI\Desktop\PFE_IDEA
powershell -File scripts\demo_live_stack.ps1
```

---

## 8. Arrêter les services

```powershell
# Smart-Eng Docker
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
docker compose down

# Arrêter l'API Python locale (port 8000)
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

# Chatbot
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\scripts\stop.ps1

# IoT Docker
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\iot-edge\infra\docker
docker compose down

# EMQX seul
docker stop docker-emqx-1

# HorizonX dashboard (port 8888)
Get-NetTCPConnection -LocalPort 8888 -State Listen -ErrorAction SilentlyContinue |
  ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

---

## 9. Conflits de ports

| Port | Smart-Eng (batch) | IoT (full stack) |
|------|-------------------|------------------|
| 3000 | Grafana | Grafana |
| 5000 | MLflow | MLflow |
| 8000 | API FastAPI | inference-server |
| 8080 | Kafka UI | Spark Master UI |
| 9090 | Prometheus | Prometheus |

**Règle :** pour la soutenance, utiliser **Smart-Eng + EMQX + dashboard MQTT** — pas les deux stacks Docker complètes en parallèle.

---

## 10. Dépannage rapide

| Problème | Commande / action |
|----------|-------------------|
| Modèle `.pkl` absent | `python workflow.py --step um6p` dans `apps\ml-api` |
| API `degraded` / modèle non chargé | Utiliser `.\start_api_local.ps1` (LightGBM local), pas le conteneur Docker API |
| Port 8000 occupé | `.\start_api_local.ps1 -Port 8001` ou arrêter le processus Python |
| Chatbot port occupé | `.\scripts\stop.ps1` puis `.\scripts\start.ps1` |
| Images Docker `manifest unknown` | `docker compose pull` dans le bon dossier ; tags corrigés dans `vibe_agent\...\docker-compose.yml` |
| Bitnami images introuvables | Compose IoT utilise `bitnamilegacy/*` (archive Broadcom) |
| Pull Docker lent / timeout | Relancer `docker pull <image>` une par une |

---

## 11. Arborescence des scripts principaux

```
PFE_IDEA/
├── command-services.md                    ← ce fichier
├── scripts/demo_live_stack.ps1            ← vérif démo soutenance
├── apps/ml-api/
│   ├── start_local_stack.ps1              ← stack Smart-Eng complète
│   ├── start_api_local.ps1                ← API LightGBM locale
│   ├── workflow.py                        ← um6p, dev-check, stack-up…
│   └── Makefile
├── apps/command-center/                          ← npm run dev (port 5173)
├── pfe_brain/scripts/
│   ├── setup.ps1 | start.ps1 | stop.ps1
└── apps/iot-edge/
    ├── infra/docker/docker-compose.yml
    └── scripts/
        ├── mqtt_live_dashboard.py
        ├── run_soutenance_demo.ps1
        └── demo_one_day_um6p.ps1
```

---

*Dernière mise à jour : juillet 2026 — branche `feat/um6p-drift-monitoring`.*

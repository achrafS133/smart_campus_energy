# PFE Frontend — Portail unifié Smart Campus Energy

**Projet :** PFE Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026  
**Objectif :** Un seul site web « operations hub » qui regroupe les dashboards et APIs du monorepo, avec accès direct au chatbot **Campus Energy Advisor**.

> Document d’architecture uniquement — pas d’implémentation dans ce fichier.

---

## 1. Vision produit

| Besoin | Réponse du portail |
|--------|-------------------|
| Trop d’URLs locales (Grafana, Prometheus, FastAPI, MLflow, …) | **Une page d’accueil** avec cartes cliquables |
| Jury / démo soutenance | **Vue « Soutenance »** : liens essentiels + statut services |
| Chatbot multi-agent | **Carte dédiée** → ouverture de `http://localhost:8091/` |
| Deux stacks (Smart-Eng vs IoT) | **Profils d’environnement** : `batch` / `iot` / `full` |
| Observabilité | **Section Monitoring** : Grafana + Prometheus + métriques APIs |

---

## 2. Architecture logique (C4 — conteneur)

```mermaid
flowchart TB
    subgraph Users["Utilisateurs"]
        JURY["Jury / encadrants"]
        DEV["Développeur / démo"]
    end

    subgraph Portal["apps/command-center — Portail web"]
        SHELL["App shell · navigation · auth légère"]
        HOME["Page Accueil · grille outils"]
        MON["Page Monitoring"]
        ML["Page ML & APIs"]
        IOT["Page IoT & Streaming"]
        CHAT["Lien Chatbot → nouvel onglet"]
    end

    subgraph Brain["pfe_brain — existant"]
        CHATUI["Campus Energy Advisor UI"]
        CHATAPI["FastAPI :8091"]
    end

    subgraph Batch["Smart-Eng stack"]
        API_SE["FastAPI :8000"]
        GRAF_SE["Grafana :3000"]
        PROM_SE["Prometheus :9090"]
        MLF_SE["MLflow :5000"]
        KUI_SE["Kafka UI :8080"]
    end

    subgraph IoT["smart-campus-iot stack"]
        API_IOT["Inference :8000"]
        HZX["HorizonX :8888"]
        EMQX["EMQX :18083"]
        MINIO["MinIO :9001"]
        SPARK["Spark UI :8080"]
        FEAST["Feast :6566"]
        GRAF_IOT["Grafana :3000"]
        PROM_IOT["Prometheus :9090"]
        MLF_IOT["MLflow :5000"]
    end

    JURY --> SHELL
    DEV --> SHELL
    SHELL --> HOME & MON & ML & IOT
    HOME --> CHAT
    CHAT -->|redirect / iframe option| CHATUI
    CHATUI --> CHATAPI
    MON --> GRAF_SE & PROM_SE & GRAF_IOT & PROM_IOT
    ML --> API_SE & MLF_SE & API_IOT & MLF_IOT
    IOT --> HZX & EMQX & MINIO & SPARK & FEAST & KUI_SE
```

---

## 3. Structure du site (sitemap)

```
/                          → Accueil (hub + statut global)
├── /monitoring            → Observabilité (Grafana, Prometheus)
├── /ml-apis               → MLflow, FastAPI docs, métriques modèles
├── /iot-stream            → MQTT, Kafka, Spark, HorizonX, Feast
├── /chatbot               → Redirection vers http://localhost:8091/
├── /soutenance            → Mode démo (5–8 liens critiques)
├── /docs                  → Liens docs monorepo (architecture, rapport)
└── /settings              → Profil stack (batch | iot), URLs custom
```

### Navigation principale (topbar portail)

| Zone | Contenu |
|------|---------|
| Gauche | Logo UMI · UM6P + **Smart Campus Hub** |
| Centre | Onglets : Accueil · Monitoring · ML & APIs · IoT · Soutenance |
| Droite | Indicateur stack actif · bouton **Campus Energy Advisor** (or) |

---

## 4. Page Accueil — grille des outils

Chaque outil = **carte** (icône, nom, description courte, badge statut, bouton Ouvrir).

### 4.1 Carte prioritaire — Chatbot

| Champ | Valeur |
|-------|--------|
| Titre | **Campus Energy Advisor** |
| Sous-titre | Multi-agent Graph-RAG · UMI/UM6P |
| URL | `http://localhost:8091/` |
| Comportement clic | `window.open(url, '_blank')` ou navigation même onglet selon préférence |
| Badge | Vert si `GET /health` sur 8091 OK |
| Visuel | Carte plus large (2 colonnes) · bordure or · robot avatar |

### 4.2 Catalogue outils — Smart-Eng (profil `batch`)

| ID | Outil | URL locale | Rôle |
|----|-------|------------|------|
| `se-api` | FastAPI Smart-Eng | http://localhost:8000/docs | Prédiction XGBoost, `/metrics` |
| `se-grafana` | Grafana | http://localhost:3000 | Dashboards énergie / API |
| `se-prometheus` | Prometheus | http://localhost:9090 | Métriques & alertes |
| `se-mlflow` | MLflow | http://localhost:5000 | Registry & runs |
| `se-kafka-ui` | Kafka UI | http://localhost:8080 | Topics & consumers |

### 4.3 Catalogue outils — smart-campus-iot (profil `iot`)

| ID | Outil | URL locale | Rôle |
|----|-------|------------|------|
| `iot-horizonx` | HorizonX | http://localhost:8888/dashboard.html | Live MQTT campus |
| `iot-emqx` | EMQX Dashboard | http://localhost:18083 | Broker MQTT |
| `iot-inference` | Inference API | http://localhost:8000/docs | ONNX LSTM / anomalies |
| `iot-spark` | Spark Master UI | http://localhost:8080 | Jobs streaming |
| `iot-minio` | MinIO Console | http://localhost:9001 | Delta / artefacts |
| `iot-feast` | Feast Online | http://localhost:6566 | Feature store |
| `iot-grafana` | Grafana | http://localhost:3000 | Dashboards IoT |
| `iot-prometheus` | Prometheus | http://localhost:9090 | Scrape multi-cibles |
| `iot-mlflow` | MLflow | http://localhost:5000 | Tracking IoT |

### 4.4 Matrice de conflits ports (à afficher dans Settings)

Le portail doit **avertir** si deux stacks tournent en parallèle (3000, 5000, 8000, 8080, 9090 en conflit). Recommandation UI : un seul profil actif à la fois en local.

---

## 5. Architecture technique frontend (proposée)

```mermaid
flowchart LR
    subgraph FE["apps/command-center/"]
        VITE["Vite + React ou Vue"]
        ROUTER["React Router"]
        REG["tools.registry.json"]
        HEALTH["health.service.ts"]
        UI["components: ToolCard, TopBar, StatusChip"]
    end

    REG --> UI
    HEALTH -->|fetch /health| Brain[":8091"]
    HEALTH -->|fetch /health| APIs[":8000"]
    UI -->|href target _blank| External["Grafana, Prometheus, …"]
```

| Couche | Choix recommandé | Justification |
|--------|------------------|---------------|
| Framework | **React + Vite** ou **Vue 3** | Léger, cartes dynamiques, démo rapide |
| Style | Tailwind ou CSS variables (navy + or, aligné `pfe_brain`) | Cohérence visuelle jury |
| Config outils | `tools.registry.json` | URLs/ports modifiables sans rebuild |
| Santé services | Polling `GET /health` ou HEAD | Badge vert/orange/rouge sur cartes |
| Chatbot | Lien externe vers `:8091` | Réutilise l’UI existante `pfe_brain` |
| Auth | Optionnel phase 1 | Localhost : pas d’auth ; prod : reverse proxy |

**Pas d’embed Grafana/Prometheus en iframe en phase 1** (CORS / cookies) — liens **Ouvrir** en nouvel onglet.

---

## 6. Arborescence projet `apps/command-center/` (futur)

```
apps/command-center/
├── README.md
├── package.json
├── vite.config.ts
├── public/
│   ├── favicon.ico
│   └── assets/logos/          # UMI, UM6P, stack icons
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── config/
│   │   ├── tools.registry.json    # Catalogue URLs + profils batch/iot
│   │   └── environments.ts        # localhost | staging | cloud
│   ├── layouts/
│   │   ├── AppShell.tsx           # Topbar + sidebar
│   │   └── SoutenanceLayout.tsx
│   ├── pages/
│   │   ├── HomePage.tsx           # Grille + carte chatbot
│   │   ├── MonitoringPage.tsx
│   │   ├── MlApisPage.tsx
│   │   ├── IotStreamPage.tsx
│   │   ├── SoutenancePage.tsx
│   │   └── SettingsPage.tsx
│   ├── components/
│   │   ├── ToolCard.tsx
│   │   ├── ChatbotHeroCard.tsx    # CTA → :8091
│   │   ├── ServiceStatusBadge.tsx
│   │   ├── StackProfileSwitcher.tsx
│   │   └── TopBar.tsx
│   ├── services/
│   │   ├── healthCheck.ts
│   │   └── toolRegistry.ts
│   └── styles/
│       └── theme.css              # --navy, --gold (même tokens que pfe_brain)
└── docker/
    └── Dockerfile                 # nginx static + optional API proxy
```

---

## 7. Flux utilisateur — clic Chatbot

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant P as apps/command-center
    participant B as pfe_brain :8091

    U->>P: Clic « Campus Energy Advisor »
    P->>B: GET /health (optionnel, badge)
    alt Service OK
        P->>U: Ouvre http://localhost:8091/
        U->>B: Dashboard chat + agent rail
    else Service down
        P->>U: Toast + lien « Démarrer pfe_brain »
    end
```

Commande démarrage chatbot (référence ops) :

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\scripts\start.ps1
```

---

## 8. Déploiement & ports (référence)

| Service portail | Port proposé | Note |
|-----------------|--------------|------|
| **apps/command-center** (dev) | **5173** (Vite default) ou **8085** | Ne pas collisionner avec stacks existantes |
| **apps/command-center** (prod static) | **80** / **443** | Derrière nginx ou Cloud Run |
| **Campus Energy Advisor** | **8091** | Inchangé — lien direct depuis le hub |

### Reverse proxy (option prod)

```
https://campus-hub.local/
  /           → apps/command-center (static)
  /advisor/   → proxy → localhost:8091 (pfe_brain)
  /grafana/   → proxy → localhost:3000 (optionnel)
```

---

## 9. Page Soutenance (mode démo)

Ordre recommandé des cartes pour le jury :

1. **Campus Energy Advisor** → `http://localhost:8091/`
2. **HorizonX** (si stack IoT) → `http://localhost:8888/dashboard.html`
3. **Grafana** → `http://localhost:3000`
4. **FastAPI** → `http://localhost:8000/docs`
5. **MLflow** → `http://localhost:5000`
6. **Prometheus** → `http://localhost:9090`
7. Lien **Architecture** → `docs/architecture/README.md` (ou page Docs du portail)

---

## 10. Roadmap implémentation (hors scope doc)

| Phase | Livrable |
|-------|----------|
| **P0** | `HomePage` + `tools.registry.json` + carte chatbot → 8091 |
| **P1** | Health checks + badges + switch profil batch/iot |
| **P2** | Pages Monitoring / ML / IoT filtrées par profil |
| **P3** | Mode Soutenance + capture statut pour rapport |
| **P4** | Docker nginx + proxy `/advisor` (optionnel) |

---

## 11. Liens monorepo

| Ressource | Chemin |
|-----------|--------|
| Architecture globale | `docs/architecture/README.md` |
| Structure dossiers | `docs/architecture/STRUCTURE.md` |
| Chatbot backend | `apps/brain/` |
| Stack batch | `apps/ml-api/docker-compose.yml` |
| Stack IoT | `apps/iot-edge/infra/docker/docker-compose.yml` |
| Chatbot URL | **http://localhost:8091/** |

---

*Document généré pour cadrer le frontend portail PFE — structure et architecture uniquement.*

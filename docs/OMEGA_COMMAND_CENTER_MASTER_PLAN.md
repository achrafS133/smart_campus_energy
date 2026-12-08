# CAMPUS Ω — Master Plan (Command Center Upgrade)

**Projet :** PFE Smart Campus Energy · UM6P Benguerir  
**Objectif :** Transformer le portail + dashboards dispersés en un **Command Center** style OMEGA OS — une seule interface futuriste pour superviser pipeline, ML, IoT et jalons PFE.  
**Route cible :** http://localhost:5173/command-center  
**Horizon jury :** soutenance 5–8 min live + questions techniques  

---

## 0. État actuel vs cible

| Dimension | Aujourd'hui | Cible OMEGA |
|-----------|-------------|-------------|
| UX | Portail launcher + onglets externes | Single pane of glass fullscreen |
| IoT live | HorizonX HTML séparé (`:8888`) | Intégré centre + SSE |
| ML ops | Grafana séparé (`:3000`) | Panels embed + métriques sidebar |
| Knowledge | pfe_brain Mermaid séparé | Graphe central cliquable |
| Objectifs PFE | Slides / rapport | Macro/Meso/Micro live |
| Stack demo | 4 terminaux, conflits ports | Profil **demo** unifié |

**Phase 1 déjà livrée :** boilerplate React (`apps/command-center/src/components/omega/*`, route `/command-center`).

---

## 1. Vision produit — CAMPUS Ω

### 1.1 Promesse (1 phrase jury)

> « CAMPUS Ω est le poste de commande du jumeau numérique énergétique UM6P : ingestion MQTT, pipeline Medallion, LightGBM en production, drift PSI et objectifs PFE — tout en un écran. »

### 1.2 Personas

| Persona | Besoin | Panneau principal |
|---------|--------|-------------------|
| **Jury / encadrant** | Comprendre architecture + preuves ML | Graphe central + FLOW |
| **Opérateur campus** | Charge live, anomalies | Métriques gauche + alertes |
| **Étudiant (toi)** | Avancement PFE, démo reproductible | Objectifs droite |

### 1.3 Principes UX (inspirés OMEGA)

1. **Dark command center** — fond `#020204`, accents cyan `#22d3ee`, monospace pour métriques  
2. **Density without chaos** — 3 colonnes fixes, pas de scroll global  
3. **Live first** — tout chiffre affiché doit avoir une source API identifiable  
4. **Click-to-drill** — node graphe → détail service / lien externe  
5. **Demo-safe** — mode dégradé gracieux si un service est down  

---

## 2. Cartographie OMEGA → Smart Campus

### 2.1 Layout (wireframe logique)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ CAMPUS Ω │ FLOW: stable │ LOAD 119 kW │ ROOMS 22 │ WAPE 2.07% │ SVC 5/5 │
├─────────────┬────────────────────────────────────────┬─────────────────────┤
│ LEFT 240px  │           CENTER (flex)              │ RIGHT 260px         │
│             │                                      │                     │
│ Capteurs    │     Graphe pipeline layered          │ MACRO objectifs     │
│ MQTT count  │     (nodes = entités campus)         │ MESO objectifs      │
│ WAPE / IF   │                                      │ MICRO tâches        │
│ Health svc  │     [Bronze][Silver][Gold] bands     │ Projets + badges    │
│ Sparkline   │                                      │ Maturité % rings    │
│ Anomalies   │                                      │ Alertes récentes    │
├─────────────┴────────────────────────────────────────┴─────────────────────┤
│ DOMAIN ACTIVITY: MQTT ████ Kafka ██ Spark █ FastAPI ███ MLflow ██       │
└──────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Mapping sémantique complet

| OMEGA | Smart Campus | Source données |
|-------|--------------|----------------|
| NOTES (378) | **Entités graphe** (29 ontology + 22 salles) | `campusGraph.ts`, pfe_brain bootstrap |
| EDGES (1816) | **Relations pipeline** (INGESTS, TRAINS, SERVES…) | `PFE_RELATIONS` |
| FLOW stable | **Stack health** composite | `/health` API, EMQX, HorizonX |
| Vélocité 12 sem | **Timeline charge kW** 60 points | HorizonX `/api/state` |
| Projets ACTIF | smart-eng, iot, brain, cloud | `campusObjectives.ts` + health |
| Maturité 80% | ML 92 · MLOps 85 · IoT 78 · Livrables 65 | Calcul pondéré |
| Domain activity | MQTT, Kafka, Spark, API, Grafana | Prometheus + HorizonX |

### 2.3 Graphe central — layers (L0→L6)

| Layer | Nodes | Couleur |
|-------|-------|---------|
| L0 PROJECT | Smart Campus Energy | gold |
| L1 STACKS | Smart-Eng, smart-campus-iot | cyan |
| L2 PIPELINES | Data, AI, Analytics, Edge | slate |
| L3 MEDALLION | Bronze, Silver, Gold | gold gradient |
| L4 MODELS | LightGBM, IF, XGBoost ref | emerald |
| L5 SERVING | FastAPI, Cloud Run, MLflow | cyan |
| L6 EDGE | EMQX, Kafka, HorizonX | violet |

**Phase 3 :** remplacer positions statiques par layout force-directed (Cytoscape).

---

## 3. Architecture technique

### 3.1 Diagramme composants

```mermaid
flowchart TB
  subgraph UI["apps/command-center /command-center"]
    CC[CommandCenterPage]
    Hook[useCommandCenterData]
    SSE[useHorizonxSSE]
    Graph[CampusGraphView]
    Left[MetricsSidebar]
    Right[ObjectiveTracker]
  end

  subgraph Proxies["Vite dev proxies"]
    P1["/api/horizonx/*"]
    P2["/api/ml/*"]
    P3["/health/*"]
  end

  subgraph Services
    HX[HorizonX :8888]
    API[FastAPI :8000]
    BRAIN[pfe_brain :8091]
    GRAF[Grafana :3000]
    PROM[Prometheus :9090]
    EMQX[EMQX :1883]
  end

  CC --> Hook
  CC --> SSE
  Hook --> P1 & P2 & P3
  SSE --> P1
  Graph --> BRAIN
  P1 --> HX
  P2 --> API
  P3 --> API & BRAIN & GRAF & EMQX
  API --> PROM
```

### 3.2 API unifiée (Phase 4 — backend agrégateur)

Créer **`apps/ml-api/pipeline_2_ai/serving/command_center.py`** ou micro-route dans `main.py` :

```http
GET /command-center/snapshot
```

**Réponse JSON :**
```json
{
  "flow": "stable",
  "campus": { "load_kw": 119.4, "active_rooms": 22, "mqtt_messages": 2640 },
  "ml": { "model": "um6p-lightgbm-campus", "wape": 0.0207, "anomaly_loaded": true },
  "services": { "api": "up", "mlflow": "up", "grafana": "up", "emqx": "up", "brain": "up" },
  "prometheus": { "predictions_total": 142, "anomaly_rate": 0.03, "psi_max": 0.12 },
  "objectives": { "macro_done": 4, "macro_total": 4 },
  "updated_at": "2026-07-25T14:00:00Z"
}
```

**Avantage :** 1 seul poll frontend, pas 6 proxies parallèles.

### 3.3 Stack recommandée (finale)

| Couche | Technologie | Version cible |
|--------|-------------|---------------|
| Framework | React + Vite + TypeScript | existant |
| Routing | React Router | existant |
| Style | Tailwind 3 + tokens Ω | existant |
| Graph P2 | **cytoscape** + **react-cytoscapejs** | ^3.30 |
| Charts | **recharts** | ^2.x |
| Icons | **lucide-react** | ^0.x |
| 3D (option) | **@react-three/fiber** + drei | Phase 5 |
| State | React hooks + optional **zustand** | si complexité |
| SSE | Native EventSource | HorizonX |
| Tests | Vitest + Testing Library | Phase 6 |

---

## 4. Plan d'implémentation — 6 phases

### Phase 1 — Foundation ✅ (DONE)

**Durée :** 1 jour · **Statut :** livré

| Tâche | Fichier | Statut |
|-------|---------|--------|
| Route fullscreen `/command-center` | `App.tsx` | ✅ |
| Layout 3 colonnes + FLOW bar | `CommandCenterPage.tsx` | ✅ |
| Graphe SVG static layered | `CampusGraphView.tsx` | ✅ |
| Sidebar métriques | `MetricsSidebar.tsx` | ✅ |
| Tracker objectifs | `ObjectiveTracker.tsx` | ✅ |
| Strip domaines | `DomainActivityStrip.tsx` | ✅ |
| Hook health poll | `useCommandCenterData.ts` | ✅ |
| Proxies horizonx + model-info | `vite.config.ts` | ✅ |
| Doc initiale | `docs/OMEGA_COMMAND_CENTER_PLAN.md` | ✅ |

**DoD Phase 1 :** page s'affiche sans erreur, health poll OK, graphe visible.

---

### Phase 2 — Live Data Layer

**Durée :** 2–3 jours · **Priorité :** HAUTE (avant jury)

| # | Tâche | Détail | Effort |
|---|-------|--------|--------|
| 2.1 | **SSE HorizonX** | Hook `useHorizonxSSE` → `/events`, update load/rooms/messages | 4h |
| 2.2 | **Timeline live** | Remplacer sparkline mock par vraie courbe `/api/state.timeline` | 3h |
| 2.3 | **Prometheus proxy** | Vite proxy `/api/prom/query?query=...` → `:9090/api/v1/query` | 2h |
| 2.4 | **Métriques ML live** | predictions_total, anomaly_rate, psi from Prometheus | 4h |
| 2.5 | **FLOW logic** | Règles : stable = API+MQTT ; degraded = API only ; offline | 2h |
| 2.6 | **Mode démo** | Bouton « Replay MQTT » → appelle script ou lien doc | 1h |
| 2.7 | **Registry tool** | Ajouter carte « CAMPUS Ω » dans `tools.registry.json` | 30m |

**Fichiers à créer/modifier :**
```
src/hooks/useHorizonxSSE.ts
src/hooks/usePrometheusMetric.ts
src/components/omega/LiveTimelineChart.tsx   (recharts)
vite.config.ts                               (+ prom proxy)
src/config/tools.registry.json
```

**DoD Phase 2 :** LOAD kW bouge en live pendant replay ; sparkline = vraies données ; FLOW vert en démo.

---

### Phase 3 — Interactive Graph (Cytoscape)

**Durée :** 3–4 jours · **Priorité :** MOYENNE (wow jury)

| # | Tâche | Détail |
|---|-------|--------|
| 3.1 | Install cytoscape + layout dagre | `npm i cytoscape react-cytoscapejs cytoscape-dagre` |
| 3.2 | Remplacer SVG par Cytoscape | Nodes/edges from `campusGraph.ts` |
| 3.3 | Styles OMEGA | Glow cyan on hover, layer background bands |
| 3.4 | Click node → DetailDrawer | URL service, health, description ontology |
| 3.5 | Sync avec pfe_brain | Fetch `/graph?diagram=architecture` overlay option |
| 3.6 | Mini-map + zoom controls | Coin bas-gauche comme OMEGA |

**DoD Phase 3 :** zoom/pan fluide ; clic LightGBM ouvre panel avec WAPE + lien `/docs`.

---

### Phase 4 — Unified Backend Snapshot

**Durée :** 2 jours · **Priorité :** MOYENNE

| # | Tâche | Détail |
|---|-------|--------|
| 4.1 | Route `GET /command-center/snapshot` | FastAPI agrégateur |
| 4.2 | Client Prometheus in-process | Requêtes `predictions_total`, `anomaly_detected` |
| 4.3 | Optional Redis/HorizonX ping | Si IoT stack up |
| 4.4 | Cache 5s | Éviter surcharge Prometheus |
| 4.5 | Frontend : 1 hook `useSnapshot()` | Remplace multiples polls |

**DoD Phase 4 :** 1 request remplace 6 ; latence < 500ms local.

---

### Phase 5 — Polish & Jury Experience

**Durée :** 2–3 jours · **Priorité :** HAUTE (semaine jury)

| # | Tâche | Détail |
|---|-------|--------|
| 5.1 | **Profil demo** `start_demo.ps1` | Lance stack minimale + ouvre `/command-center` |
| 5.2 | **Fullscreen F11 script** | `step5_soutenance_prep.ps1` inclut Ω Center |
| 5.3 | **Alert panel** | Badge rouge si anomaly_rate > seuil |
| 5.4 | **Cloud Run card** | Lien prod + latence ms |
| 5.5 | **Export PNG** | Screenshot graphe pour PPT |
| 5.6 | **Responsive tablet** | Layout 1 col pour projecteur |
| 5.7 | **Objectifs persistants** | localStorage checkboxes Micro |

**DoD Phase 5 :** démo 5 min reproductible depuis 1 script.

---

### Phase 6 — Optional 3D & Advanced

**Durée :** 3–5 jours · **Priorité :** BASSE (bonus jury)

| # | Tâche | Détail |
|---|-------|--------|
| 6.1 | Three.js force graph 22 salles | Bâtiments GU / Science / Engineering |
| 6.2 | Particules MQTT sur edges animées | |
| 6.3 | Grafana iframe embed | Panel drift PSI inline |
| 6.4 | Control actions | POST replay, restart container (admin) |

---

## 5. Calendrier recommandé (3 semaines)

| Semaine | Phases | Livrable jury |
|---------|--------|---------------|
| **S1** | Phase 2 complete | Live metrics + SSE |
| **S2** | Phase 3 + 5.1–5.3 | Graph interactif + script démo |
| **S3** | Phase 4 + 5.4–5.7 | Snapshot API + polish PPT |

**Minimum viable jury (si peu de temps) :** Phase 1 ✅ + Phase 2.1–2.5 + Phase 5.1.

---

## 6. Design system Ω

### 6.1 Tokens Tailwind (à ajouter `tailwind.config.js`)

```js
colors: {
  omega: {
    bg: "#020204",
    panel: "#0a0a0f",
    cyan: "#22d3ee",
    gold: "#c9a227",
    violet: "#a78bfa",
    emerald: "#34d399",
  }
}
fontFamily: {
  mono: ["JetBrains Mono", "ui-monospace", "monospace"],
}
```

### 6.2 Typographie

| Élément | Style |
|---------|-------|
| Titre Ω | `text-lg tracking-[0.2em] text-omega-cyan font-mono` |
| KPI value | `text-2xl font-bold font-mono text-white` |
| Label | `text-[10px] uppercase tracking-widest text-slate-500` |
| Status ACTIF | `text-emerald-400 border-emerald-500/30` |
| EN MOUVEMENT | `text-cyan-300 animate-pulse` |

### 6.3 Animations

- FLOW dot : `animate-pulse`  
- Node selected : `drop-shadow` cyan  
- SSE tick : flash KPI 200ms on update  
- Domain bars : transition height 300ms ease  

---

## 7. Intégration stack existante

### 7.1 Profil démo soutenance (éviter conflits ports)

```powershell
# Terminal 1 — Smart-Eng (sans conflit)
cd apps\ml-api
.\start_local_stack.ps1

# Terminal 2 — IoT minimal
cd apps\iot-edge\infra\docker
docker compose up -d emqx
python scripts\mqtt_live_dashboard.py

# Terminal 3 — Frontend + Ω Center
cd apps/command-center
npm run dev
# → http://localhost:5173/command-center

# Terminal 4 — Chatbot
cd apps/brain
.\scripts\start.ps1

# Replay MQTT (avant jury)
cd apps\iot-edge
powershell -File scripts\demo_one_day_um6p.ps1
```

### 7.2 Liens depuis portail existant

- HomePage : hero CTA « Ouvrir CAMPUS Ω »  
- SoutenancePage : étape 0 = Command Center  
- `tools.registry.json` : tool `campus-omega` featured  

---

## 8. Script oral jury (2 min sur Ω Center)

1. **0:00** — « Voici CAMPUS Ω, le poste de commande unifié du jumeau numérique. »  
2. **0:20** — FLOW vert → stack stable · WAPE 2,07 % · 22 salles actives  
3. **0:45** — Graphe : Bronze→Gold→LightGBM→FastAPI→Cloud Run  
4. **1:10** — Panneau droit : objectifs Macro atteints (WAPE, MLOps, Cloud Run)  
5. **1:30** — Courbe load live MQTT (replay 1 jour UM6P)  
6. **1:50** — Transition chatbot : « même graphe de connaissances, questions jury »  

---

## 9. Risques & mitigations

| Risque | Impact | Mitigation |
|--------|--------|------------|
| Conflits ports batch/IoT | Ω incomplet | Profil demo EMQX-only documenté |
| HorizonX down | Pas de load live | FLOW degraded + valeurs cache |
| Prometheus absent | Pas anomaly rate | Fallback static + badge gris |
| Graph perf mobile | Lag projecteur | Mode SVG simple toggle |
| Scope creep 3D | Retard jury | Phase 6 optionnelle only |

---

## 10. Definition of Done — Release Ω v1.0

- [ ] `/command-center` fullscreen stable 30 min sans crash  
- [ ] LOAD kW + MQTT messages live (SSE ou poll ≤ 8s)  
- [ ] Graphe cliquable (min. 5 nodes avec lien service)  
- [ ] FLOW reflète vraie santé API + MQTT  
- [ ] Objectifs Macro/Meso cohérents avec rapport PFE  
- [ ] Script `demo_one_day_um6p.ps1` documenté dans plan  
- [ ] Capture PNG exportable pour PPT  
- [ ] `npm run build` passe sans erreur TS  
- [ ] Entrée depuis portail + soutenance page  

---

## 11. Structure fichiers cible (fin Phase 5)

```
apps/command-center/src/
  pages/CommandCenterPage.tsx
  components/omega/
    FlowStatusBar.tsx
    MetricsSidebar.tsx
    CampusGraphView.tsx          → Cytoscape (P3)
    CampusGraphViewSvg.tsx       → fallback
    ObjectiveTracker.tsx
    DomainActivityStrip.tsx
    LiveTimelineChart.tsx        (P2)
    NodeDetailDrawer.tsx         (P3)
    AlertBanner.tsx              (P5)
    CloudRunCard.tsx             (P5)
  hooks/
    useCommandCenterData.ts
    useHorizonxSSE.ts            (P2)
    usePrometheusMetric.ts       (P2)
    useCommandCenterSnapshot.ts  (P4)
  data/
    campusGraph.ts
    campusObjectives.ts
  styles/omega.css               (P2)

apps/ml-api/pipeline_2_ai/serving/
  command_center.py              (P4)
  routes/command_center.py

scripts/
  start_campus_omega_demo.ps1    (P5)

docs/
  OMEGA_COMMAND_CENTER_PLAN.md
  OMEGA_COMMAND_CENTER_MASTER_PLAN.md   ← ce document
```

---

## 12. Prochaine action immédiate

**Commencer Phase 2.1** — SSE HorizonX :

1. Lire format events dans `mqtt_live_dashboard.py` (`/events`)  
2. Créer `useHorizonxSSE.ts`  
3. Brancher `FlowStatusBar` + `MetricsSidebar` sur events live  
4. Tester avec `demo_one_day_um6p.ps1`  

**Commande validation :**
```powershell
cd apps/command-center && npm run dev
# Ouvrir http://localhost:5173/command-center
# Lancer replay MQTT → LOAD doit bouger
```

---

*Document maître — CAMPUS Ω Command Center · PFE Smart Campus Energy · Achraf ER-RAHOUTI · UM6P 2025–2026*

# OMEGA Command Center — Plan d'implémentation (Smart Campus Energy)

## 1. Adaptation OMEGA OS → Smart Campus Energy

| Zone OMEGA (référence) | Équivalent Smart Campus Energy |
|------------------------|--------------------------------|
| **NOTES / nodes** | Entités pipeline : bâtiments, salles, capteurs, modèles ML, services |
| **EDGES / links** | Flux Medallion, MQTT→Kafka→Spark, features→LightGBM, API→Grafana |
| **Graph central 3D/layers** | Graphe campus : Ingestion → Processing → ML → Serving → Analytics |
| **FLOW / système stable** | Santé stack : API `:8000`, MQTT, Kafka, MLflow, drift PSI |
| **Vélocité 12 semaines** | Timeline charge campus (HorizonX) + taux prédiction API |
| **OBJECTIFS Macro/Meso/Micro** | Jalons PFE : WAPE < 3 %, latence < 5 min, démo jury, Cloud Run |
| **PROJETS + badges** | Smart-Eng (batch), IoT edge, pfe_brain, frontend — ACTIF / RALENTI |
| **Maturité globale** | Score composite : ML 92 %, MLOps 85 %, IoT 78 %, livrables 65 % |
| **Activité par domaines** | Kafka msgs/s, MQTT events, `/predict` rpm, anomalies IF |

## 2. Architecture cible

```
┌─────────────────────────────────────────────────────────────────┐
│  FLOW BAR — stack status · campus load kW · last predict · time │
├──────────────┬──────────────────────────────┬───────────────────┤
│ METRICS      │   CAMPUS GRAPH (layers)      │ OBJECTIVES        │
│ sensors      │   Bronze→Silver→Gold         │ MACRO / MESO / MICRO│
│ kafka lag    │   Buildings ↔ Models ↔ APIs  │ Projects + badges │
│ wape 2.07%   │   Cytoscape / Three.js P2    │ Maturity rings    │
│ anomalies    │                              │ Recent alerts     │
├──────────────┴──────────────────────────────┴───────────────────┤
│ DOMAIN ACTIVITY — MQTT · Spark · FastAPI · Grafana · MLflow     │
└─────────────────────────────────────────────────────────────────┘
```

**Backend unifié (Phase 2)** : `GET /api/command-center/snapshot` agrège health + HorizonX state + Prometheus + model-info.

## 3. Stack recommandée

| Couche | Choix | Raison |
|--------|-------|--------|
| Shell UI | **React 19 + Vite** (existant `apps/command-center`) | Déjà en place, proxies health |
| Style | **Tailwind 3** + tokens OMEGA (noir `#050508`, cyan `#22d3ee`) | Cohérent avec portail |
| Graph réseau | **Phase 1:** SVG/CSS layers · **Phase 2:** `cytoscape` ou `@react-three/fiber` | P1 sans deps lourdes |
| Métriques | **Phase 2:** `recharts` ou `@visx/visx` | Sparklines vélocité |
| Icônes | `lucide-react` (Phase 2) ou SVG inline (P1) | OMEGA minimal icons |
| Live IoT | SSE HorizonX `:8888/events` | Déjà implémenté |
| ML metrics | Prometheus → Grafana embed ou API proxy | Panels existants |
| Graphe knowledge | `pfe_brain` `/graph?diagram=architecture` | Réutiliser Mermaid |

## 4. Phases d'implémentation

### Phase 1 — Boilerplate (cette MR)
- [x] Route `/command-center` dans Vite
- [x] Layout 3 colonnes + barre FLOW + strip domaines
- [x] Données statiques graphe campus (ontology PFE)
- [x] Hook `useCommandCenterData` (health proxies existants)
- [x] Objectifs Macro/Meso/Micro + projets

### Phase 2 — Données live
- Proxy Vite `/api/horizonx/*`, `/api/ml/*`
- SSE subscription campus load
- Sparklines historiques (localStorage ou API)

### Phase 3 — Graph interactif
- Cytoscape.js : zoom, click node → panel détail
- Layers animés (Bronze/Silver/Gold)

### Phase 4 — 3D (optionnel jury++)
- Three.js force graph bâtiments UM6P
- Export screenshot pour PPT

### Phase 5 — Control actions
- Boutons : replay MQTT, `/health?validate=true`, open Grafana
- Alertes anomalies IF → badge rouge

## 5. Fichiers créés (Phase 1)

```
apps/command-center/src/
  pages/CommandCenterPage.tsx
  components/omega/
    FlowStatusBar.tsx
    MetricsSidebar.tsx
    CampusGraphView.tsx
    ObjectiveTracker.tsx
    DomainActivityStrip.tsx
  hooks/useCommandCenterData.ts
  data/campusGraph.ts
  data/campusObjectives.ts
```

## 6. Mapping entités graphe

| Layer | Nodes |
|-------|-------|
| L0 Root | Smart Campus Energy PFE |
| L1 Stacks | Smart-Eng, smart-campus-iot |
| L2 Pipelines | Data, AI, Analytics |
| L3 Medallion | Bronze, Silver, Gold |
| L4 Models | LightGBM prod, IF anomaly, XGBoost ref |
| L5 Serving | FastAPI, Cloud Run, MLflow |
| L6 Edge | EMQX, HorizonX, Kafka |

## 7. Démo soutenance

1. Ouvrir http://localhost:5173/command-center
2. Vérifier FLOW = vert + campus load > 0 (replay MQTT)
3. Cliquer node LightGBM → lien `/ml-apis`
4. Panneau droit : cocher objectifs WAPE / Cloud Run
5. Basculer vers chatbot pour question jury

# Command Center — Portail CAMPUS Ω

Portail unifié **React + Vite + Tailwind CSS** pour le campus énergétique UM6P : graphe 3D, drift monitoring, audit, health strip et accès au chatbot **PFE Brain**.

## Démarrage

```powershell
cd apps/command-center
npm install
npm run dev
```

Ouvrir **http://localhost:5173/** (Vite bascule sur 5174+ si le port est occupé).

### Avec la stack complète

```powershell
powershell -File ../../scripts/start_demo.ps1 -Replay -LocalApi
```

## Chatbot (PFE Brain)

```powershell
cd ../brain
.\scripts\start.ps1
```

- URL par défaut : **http://localhost:8091/**
- Health check du portail teste `:8091` et `:8094` en fallback.

## Architecture

| Fichier | Rôle |
|---------|------|
| `src/config/tools.registry.json` | URLs, ports, profils batch/iot/full |
| `src/config/environments.ts` | Environnements localhost/staging/cloud |
| `src/components/ToolCard.tsx` | Cartes outils (dark + hover) |
| `src/services/healthCheck.ts` | Polling `/health` via proxy Vite |
| `src/pages/HomePage.tsx` | Grille + switch profil |
| `src/pages/SoutenancePage.tsx` | Stepper latéral + zone démo jury |

## Profils

- **batch** — ML API (Grafana, Prometheus, MLflow, Kafka UI, FastAPI)
- **iot** — IoT edge (HorizonX, EMQX, Spark, MinIO, Feast, …)
- **full** — Union des deux catalogues

Voir aussi : [`../../docs/architecture/PIPELINE_V2.md`](../../docs/architecture/PIPELINE_V2.md)

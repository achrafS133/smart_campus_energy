# Contributing — CAMPUS Ω monorepo

Merci de contribuer au jumeau numérique énergétique UM6P. Ce dépôt regroupe plusieurs stacks sous `apps/`.

## Layout

| Stack | Path | Guide détaillé |
|-------|------|----------------|
| ML API (FastAPI, training, MLOps) | `apps/ml-api/` | [`apps/ml-api/CONTRIBUTING.md`](apps/ml-api/CONTRIBUTING.md) |
| IoT edge (MQTT, ONNX, HorizonX) | `apps/iot-edge/` | [`apps/iot-edge/README.md`](apps/iot-edge/README.md) |
| Command Center (React) | `apps/command-center/` | [`apps/command-center/README.md`](apps/command-center/README.md) |
| Brain (RAG multi-agent) | `apps/brain/` | [`apps/brain/README.md`](apps/brain/README.md) |
| Cloud deploy | `infra/gcp/` | [`infra/gcp/README.md`](infra/gcp/README.md) |

## Quick checks

```powershell
cd apps/ml-api
make dev-check          # lint + test API

cd ../iot-edge
pytest tests/unit -q
```

## Conventions

- Commits conventionnels : `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`
- Branches : `feat/…`, `fix/…` depuis `master`
- Ne pas committer secrets (`.env*`) ni binaires modèles (`*.pkl`, `*.onnx`)
- Mettre à jour les chemins dans docs/CI si vous déplacez des dossiers

Arborescence complète : [`docs/architecture/STRUCTURE.md`](docs/architecture/STRUCTURE.md)

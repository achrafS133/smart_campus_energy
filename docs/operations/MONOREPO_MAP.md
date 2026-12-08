# Carte jury — navigation monorepo CAMPUS Ω

Page unique pour retrouver rapidement **où est quoi** avant soutenance ou démo.

---

## Démarrage express

| Action | Commande | URL |
|--------|----------|-----|
| Démo jury complète | `powershell -File scripts/start_demo.ps1` | Command Center `:5173/command-center` |
| API ML locale | `apps/ml-api/start_api_local.ps1` | http://localhost:8000/docs |
| Stack ML API | `apps/ml-api/start_local_stack.ps1` | Grafana `:3000`, MLflow `:5000` |
| Chatbot RAG | `apps/brain/scripts/start.ps1` | http://localhost:8091/ |
| Frontend seul | `cd apps/command-center && npm run dev` | http://localhost:5173 |

Référence détaillée : [`COMMAND_SERVICES.md`](COMMAND_SERVICES.md).

---

## Où trouver quoi

| Besoin | Chemin |
|--------|--------|
| Présentation soutenance | `deliverables/presentation/Presentation_PFE_Energie_COMPLETE.pptx` |
| Rapport PDF | `deliverables/reports/rapport_avancement.pdf` |
| Notebook ML final UM6P | `apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb` |
| API FastAPI | `apps/ml-api/pipeline_2_ai/serving/main.py` |
| Schémas architecture | `docs/architecture/README.md` |
| Q&A jury | `docs/soutenance/JURY_QA_CHEATSHEET.md` |
| Figures & captures | `assets/figures/`, `assets/screenshots/` |
| IoT MQTT + ONNX | `apps/iot-edge/` |
| Déploiement GCP | `infra/gcp/` |

---

## Stacks & ports

ML API: Kafka :9092, MLflow :5000, API :8000, Grafana :3000  
IoT: EMQX :1883, HorizonX :8888  
Brain: :8091 | Frontend: Vite :5173

---

- Arborescence : [`../architecture/STRUCTURE.md`](../architecture/STRUCTURE.md)
- Archive : [`../../_archive/README.md`](../../_archive/README.md)

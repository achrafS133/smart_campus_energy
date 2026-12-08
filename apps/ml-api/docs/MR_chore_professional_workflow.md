# Merge Request - chore/professional-workflow -> master

## Summary

This MR introduces a professional end-to-end workflow to continue the Smart-Eng UM6P campus project consistently across local dev, Composer (Cursor), and GitLab CI/CD.

- GitLab CI/CD (`.gitlab-ci.yml`): validate -> test -> train -> build -> deploy
- Local dev tooling: Makefile, CONTRIBUTING.md, pyproject.toml, requirements-dev.txt
- UM6P serving: FastAPI serves `um6p-xgboost-campus` via `MODEL_KIND=um6p` (docker-compose volume mount)
- ML pipeline scripts: forecast training, IF training, smoke test, MLflow registration
- Composer rule: `.cursor/rules/smart-eng-workflow.mdc` (always-on project context)
- API tests: ASHRAE + UM6P schemas (7 tests, reload-safe Prometheus metrics)

## Key files

| Area | Path |
|------|------|
| CI/CD | `.gitlab-ci.yml` |
| Composer | `.cursor/rules/smart-eng-workflow.mdc` |
| Guide | `apps/ml-api/CONTRIBUTING.md` |
| Commands | `apps/ml-api/Makefile`, `workflow.py` |
| API | `pipeline_2_ai/serving/main.py`, `docker-compose.yml` |
| ML | `training/train_um6p_*.py`, `scripts/test_um6p_pipeline.py` |
| Data | `data/um6p_hourly_timeline.csv`, `data/weather_benguerir.csv` |

## Test plan

### Local (pre-merge)

```powershell
cd apps/ml-api
pip install -r requirements-dev.txt
python workflow.py --step dev-check
python workflow.py --step um6p-test
./start_local_stack.ps1
```

Verify in browser:

- [ ] http://localhost:8000/docs - schema Um6pFeatures (23 fields)
- [ ] http://localhost:8000/model-info - um6p-xgboost-campus, Production
- [ ] http://localhost:5000 - registered models include um6p-xgboost-campus
- [ ] http://localhost:8080 - Kafka topics raw_consumption, raw_weather

### GitLab CI (on MR)

- [ ] Job `lint` - ruff + black on workflow scope (allow_failure)
- [ ] Job `unit-tests` - pytest serving tests, JUnit report
- [ ] Job `train-um6p` (manual) - trains + smoke gates if data present
- [ ] Job `build-image` (master only after merge) - Docker push to registry

### Deploy (post-merge, manual)

Configure CI variables: `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_SA_KEY`  
Then run job `deploy-cloud-run` on master.

## Out of scope (follow-up MRs)

- Presentation / rapport deliverables updates
- pfe_brain changes
- Binary artefacts (*.pkl, mlflow_local/)
- Serving LightGBM (best WAPE) - requires lightgbm in serving image

## Definition of Done

- [x] dev-check equivalent passes locally
- [x] API serves UM6P model in docker-compose
- [x] CONTRIBUTING + Composer rule document the workflow
- [ ] CI green on MR
- [ ] Reviewer approves MR

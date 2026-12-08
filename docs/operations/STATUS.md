# Statut projet — Smart Campus Energy

**Dernière mise à jour :** 2026-07-15 · **Avancement global : ~95 %**

## Atteint

- [x] Jumeau numérique UM6P (385 968 points, JSON + CSV)
- [x] 10 modèles ML comparés (MAPE < 10 %)
- [x] XGBoost Production + MLflow + Cloud Run
- [x] Pipeline IoT MQTT/Kafka/Spark/Delta
- [x] LSTM charge WAPE 4,47 % · Occupation MAE 1,19
- [x] **Anomalies ONNX staging** (F1 38,1 %, `passes_staging`)
- [x] 17 graphiques + présentation **39 slides** (slide architecture)
- [x] **Rapport PDF** 28 pages (`rapport_avancement.pdf`)
- [x] Architecture documentée + `build_leak_feather.py`
- [x] Pipeline regénération (`scripts/soutenance_ready.ps1`)

## Reste (optionnel / perspectives)

- [ ] Gate production anomalies F1 ≥ 75 %
- [ ] Compteurs réels campus UM6P
- [ ] Commit git + push remote (voir `scripts/step4_optional_gaps.ps1`)
- [ ] Tests E2E Docker automatiques
- [x] Étude économique MAD (`deliverables/reports/economic_study_mad.md`)

## Regénérer tout

```powershell
powershell -File scripts/soutenance_ready.ps1
```

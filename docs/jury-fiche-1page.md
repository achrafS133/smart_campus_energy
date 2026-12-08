# FICHE JURY — 1 PAGE — CAMPUS Ω

**Achraf ER-RAHOUTI** · Master SDIA · UMI Meknès · **08/09/2026**

---

## ⚠ NOMS — À DIRE CORRECTEMENT

| Rôle | Nom exact |
|------|-----------|
| Encadrant UMI | **Pr. Ali Oubelkacem** |
| Encadrant UM6P | **Pr. Khalid Baba** (équipe AIDA) |
| Jury | **Pr. Oubelkacem** · **Pr. Bourray** · **Pr. Lahjouji** |

**❌ Ne pas dire :** Oubelkasem (avec **s**)

**Remerciements (slide 30) :** « Je remercie le **Pr. Oubelkacem**, le **Pr. Baba**, l'équipe **AIDA** et vous, membres du jury. »

---

## CHIFFRES CLÉS

WAPE **2,07 %** · RMSE **6,53 kW** · R² **0,96** · gate CI **< 3 %** · IF **~140** events (~1 %) · cutoff **`2024-05-15`** · dataset **385 968** lignes brutes · **23** Um6pFeatures

---

## URLS DÉMO (avant de entrer)

`:8000/docs` · `:5000` MLflow · `:3000` Grafana (admin/smarteng123) · `:8091` agent · `:8080` Kafka UI

**FastAPI safe live :** `/health?validate=true` → `/model-info` → `/drift` (pas `/retrain`)

---

## FIL SLIDES (31)

| # | Dis en bref |
|---|-------------|
| 1 | Bonjour · titre mémoire · encadrants **Oubelkacem** + Baba |
| 2 | Plan 6 blocs · ~15 min |
| 3–5 | Contexte UM6P · campus · 22 salles |
| 6 | Partie problématique |
| 7 | Problème : pas compteurs live · AIDA · WAPE < 3 % |
| 8 | Outage Jan–Mai · cutoff 15/05 |
| 9 | Solution MLOps · LGBM + IF · Partie 4 après |
| 10–11 | Stack 16 outils |
| 12–13 | 8 modèles → champion **LightGBM** |
| 14 | IF · histogramme · ~1 % |
| 15 | MLflow · WAPE 2,07 % |
| 16 | FastAPI screenshot · `/predict` Um6pFeatures |
| 17 | Partie 4 · 3 phases |
| 18 | Carte globale · P1 local · P2 cloud · P3 agent après BI |
| 19 | **P1** MQTT→Kafka→MinIO→MLflow→FastAPI→Grafana |
| 20 | **P2** MinIO→GCS · Kafka→Pub/Sub · Cloud Run |
| 21 | Grafana ops |
| 22–25 | Power BI 4 pages · PSI = moniteur |
| 26–27 | **P3** agent · démo chat si temps |
| 28 | Défis · 4 boîtes |
| 29 | Perspectives · 4 boîtes |
| 30 | Conclusion · remercier **Oubelkacem** |
| 31 | Merci · Q&R |

---

## ORAL PHASE 1 & 2 (rappel)

**P1 :** « Tout en Docker local : MQTT → Kafka → Medallion MinIO → MLflow → FastAPI → Grafana. »

**P2 :** « Même MLOps, mapping GCP : GCS, Pub/Sub, Cloud Run — trajectoire, pas 100 % cloud. »

---

## Q&R RAPIDE

| Question | Réponse |
|----------|---------|
| Données réelles ? | Jumeau **AIDA** · pas compteurs live |
| LightGBM ? | Meilleur sur **8 modèles** · split **temporel** 80/20 sans shuffle |
| IF sans benchmark ? | **Non supervisé** · pas de labels · triage ~140 |
| PSI élevé ? | **Moniteur** replay ≠ baseline · WAPE hold-out OK |
| Shuffle ? | Mélange interdit · fuite temporelle |

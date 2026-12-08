# Jury Q&A — Cheat sheet soutenance

Réponses courtes à apprendre par cœur. Le chatbot (:8091) peut les démontrer live.

---

## ML

### Pourquoi XGBoost en production ?

> Persistence atteint 7,5 % MAPE — excellente baseline autocorrélée. XGBoost ~8 % avec **3 ms d'inférence**, features explicables (SHAP), export ONNX/MLflow. Random Forest est proche (7,8 %) mais plus lent. LSTM meilleur sur horizon long (WAPE 4,47 %) mais 45 ms — réservé au forecasting 24h–7j, pas au serving temps réel.

### Rôle de Persistence (7,5 % MAPE) ?

> Baseline lag-1h : si la charge est stable, prédire t= t−1 est optimal. Sert de **référence obligatoire** en séries temporelles. Limite : échoue aux changements de régime (vacances, canicule). Justifie que tout modèle ML doit battre 7,5 % **et** être plus robuste aux ruptures.

### Comparaison 10 modèles ?

> Validation croisée **temporelle** (3 folds, gap 24h, pas de fuite). Métriques : MAPE, WAPE, RMSE, MAE, R², sMAPE, temps train/inférence. 4 modèles sur 10 passent MAPE < 10 % : Persistence, Moving Avg, Random Forest, XGBoost. Heatmap dans rapport + slides.

### 24 features Gold — pourquoi lags 1h/24h/168h ?

> **1h** : inertie thermique immédiate. **24h** : cycle jour/nuit (occupation, HVAC). **168h** : saisonnalité hebdomadaire (week-end campus). + cycliques sin/cos, météo Benguerir, HDD/CDD, rolling stats. Total 24 features documentées dans `DESCRIPTION_PROJET.md`.

### Généralisation 50 bâtiments / 424k échantillons ?

> Entraînement sur 50 bâtiments ASHRAE agrégés Gold ; `building_id` et `square_feet` comme features catégorielles/numériques. XGBoost gère l'hétérogénéité via arbres. Limite : pas de fine-tuning par type d'usage (hôpital vs école) — perspective clustering.

---

## Données

### Les données campus sont-elles réelles ?

> **Non pour la consommation électrique** — pas d'accès aux compteurs UM6P. **Oui pour la météo** (Open-Meteo Benguerir). Méthode : 22 salles mappées sur 22 bâtiments ASHRAE, profils cyclés sur timeline 2024–2025, 385 968 relevés horaires. Jumeau numérique **reproductible** (`um6p_digital_twin.json`), pas un substitut aux compteurs réels.

### ASHRAE + météo Benguerir ?

> ASHRAE Great Energy Predictor III = consommation réelle de bâtiments nord-américains (compétition Kaggle 2019). Chaque salle UM6P = un `building_id` ASHRAE. Météo horaire Benguerir injectée pour corrélation température/charge. Replay MQTT via `edge_gateway` simule le capteur live.

---

## Architecture

### Smart-Eng vs smart-campus-iot ?

| | Smart-Eng | smart-campus-iot |
|---|-----------|------------------|
| Mode | Cloud/batch GCP | Edge/stream local |
| Stack | GCS, Pub/Sub, Cloud Run | EMQX, Kafka, Spark, Delta |
| Rôle | Benchmark prod, MLflow, API | Démo campus live, ONNX edge |
| Complémentarité | Industrialisation ML | Expérience opérationnelle jury |

### Medallion Bronze / Silver / Gold ?

> **Bronze** : ingestion brute MQTT/Kafka, append-only. **Silver** : nettoyage, watermarking, typage, dedup. **Gold** : agrégation horaire + 24 features + labels. Delta Lake = ACID, time travel, contrats de schéma.

### Latence ingestion < 5 min ?

> MQTT → EMQX → Kafka → Spark Structured Streaming → Delta Gold. Mesure via timestamps `event_ts` vs `processed_at` + métriques Prometheus. Objectif projet : < 5 min pour VSTLF. Replay accéléré (2s/step) pour demo, pas la prod.

### EMQX, Kafka, ONNX (anomalies edge) ?

> **EMQX** : broker MQTT, 22 salles × 4 capteurs. **Kafka** : buffer découplage producteurs/consommateurs Spark. **ONNX** : modèle Isolation Forest exporté pour inférence edge légère (< 100 ms). F1 38,1 % staging — gate prod 75 % non atteint.

---

## MLOps

### MLflow + Cloud Run + traçabilité ?

> MLflow trace hyperparams, métriques, artefacts. Registre `ashrae-xgboost-elec` en Production. Cloud Run sert FastAPI + modèle embarqué (projet `pfe-smart-eng-achraf`, europe-west1). Prometheus scrape `/metrics` → Grafana. Chaque prédiction incrémente `predictions_total`.

---

## Projet / valeur

### Livrables et maturité ?

> **~95 %** : jumeau UM6P, 10 modèles ML, pipeline IoT live, portail Next.js, chatbot Graph-RAG, rapport 28p, mémoire 3,3 Mo, 38 slides, étude MAD. Manque : compteurs réels, F1 anomalies prod, git remote.

### Valeur concrète UM6P Benguerir ?

> (1) **Visibilité** charge 22 salles en quasi temps réel. (2) **Prédiction** MAPE < 10 % pour anticiper pics. (3) **Automatisation** règles Gold si charge > 90 %. (4) **Économie estimée** ~170 000 MAD/an à 8 % optimisation. (5) **Assistant** pour équipes non techniques.

### Limites et perspectives ?

> Pas de compteurs réels ; jumeau ASHRAE ≠ profil Maroc exact. Anomalies F1 38 % (staging). Règles Gold statiques (pas de RL). Perspectives : compteurs UM6P, Feast feature store, RL dispatch, GNN multi-bâtiments, gate anomalies prod, audit ONEE tarif réel.

---

## Chiffres à ne jamais oublier

| Métrique | Valeur |
|----------|--------|
| Salles / points jumeau | 22 / 385 968 |
| MAPE Persistence | 7,5 % |
| MAPE XGBoost prod | ~8 % |
| LSTM WAPE | 4,47 % |
| Occupation MAE | 1,19 |
| Anomaly F1 | 38,1 % (staging) |
| Budget annuel estimé | 2,1 M MAD |
| Économie 8 % | ~170 k MAD/an |
| Latence XGBoost | 3 ms |
| Messages MQTT replay 1j | ~2 640 |

---

## Questions pièges — réponses honnêtes

**« Pourquoi ne pas utiliser uniquement Persistence à 7,5 % ? »**  
> En prod on veut robustesse aux ruptures et features météo. XGBoost égale Persistence en MAPE moyen mais généralise mieux sur 50 bâtiments et alimente les règles Gold + API.

**« Votre F1 anomalies est faible. »**  
> Déséquilibre classes (< 2 % anomalies). F1 38 % passe le gate staging (35 %), pas production (75 %). ONNX exporté pour demo edge. Perspective : SMOTE, seuil adaptatif, labels réels.

**« C'est de la vraie science ou une demo ? »**  
> Pipeline et méthodologie sont industriels (Medallion, MLOps, CV temporelle). Les **données campus** sont un jumeau documenté — je le dis explicitement partout. La contribution est l'architecture reproductible, pas une prétention de mesure réelle.

---

## Demo chatbot — 3 questions à préparer

1. **« Pourquoi XGBoost ? »** — bouton prêt dans l'UI  
2. **« Les données sont-elles réelles ? »** — jumeau ASHRAE  
3. **« Quelle valeur pour UM6P ? »** — budget MAD + optimisation

Temps réponse attendu : 15–30 s. Si timeout → lire la réponse ci-dessus.

# Script oral — Soutenance PFE CAMPUS Ω

> **Pour PDF :** ouvrir ce fichier `.md` dans Word ou convertir avec Pandoc (`pandoc ORAL_JURY_ACHRAF.md -o ORAL_JURY_ACHRAF.pdf`).

**Orateur :** Achraf ER-RAHOUTI  
**Projet :** Plateforme d'Analyse Énergétique Dynamique — Jumeau Numérique Campus UM6P Benguerir  
**Support :** 31 slides — `Presentation_PFE_Energie_ACHRAF_ERRAHOUTI_MINIMAL.pptx`  
**Durée cible :** ~15 min exposé · ~5 min démonstration live · Q&R

---

## Cadre temporel

| Phase | Slides | Durée | Contenu |
|-------|--------|-------|---------|
| **Exposé** | 01 → 14 | ~15 min | Contexte, problème, architecture, qualité données, stack, modèles |
| **Démonstration** | 15 → 26 | ~5 min | MLflow, API, pipelines, Power BI, Brain, Grafana |
| **Clôture** | 27 → 31 | ~3 min | Limites, transparence jumeau, perspectives, conclusion |
| **Q&R** | 31+ | jury | Réponses ancrées mémoire + démo si demandée |

### Bloc démo live — ordre et URLs (slides 15 → 26)

Lancer avant la soutenance : `powershell -File scripts/start_demo.ps1` (ou `cd apps/ml-api && make stack-up`).

| Ordre | Slide | Action live | URL |
|-------|-------|-------------|-----|
| 1 | 15 | MLflow Registry — modèle **Production** `um6p-lightgbm-campus` · anomalie **v21** (ne pas montrer v22 copie) | http://localhost:5000 |
| 2 | 16 | Swagger — `POST /predict`, `POST /anomaly`, `GET /drift` | http://localhost:8000/docs |
| 3 | 20–23 | Power BI — slides statiques `dashboards.pdf` (Executive, Trends, Weather, MLOps & Drift) | `campus_energy_CLEAN.pbix` (Desktop) |
| 4 | 25 | Brain — pipeline unifié (slide) puis question live SSE `[1][2]` slide 26 | http://localhost:8091 |
| 5 | 27 | Grafana — dashboard campus, latence API | http://localhost:3000 (`admin` / `smarteng123`) |

**Chiffres clés à citer (ne pas inventer d'autres) :** WAPE **2,07 %** · RMSE **6,529 kW** · R² **0,9603** · ~**140** événements IF · `operational_start` **2024-05-15** · gate CI WAPE **< 3 %** · PSI max **≈ 6,97** (moniteur, pas bug).

---

## Slide 01 — Achraf ER-RAHOUTI · jury

**Ce que je dis :**  
Mesdames, Messieurs les membres du jury, Pr. Oubelkacem, Pr. Baba, bonjour. Je suis Achraf ER-RAHOUTI, diplômé du Master Sciences des Données et Intelligence Artificielle à l'Université Moulay Ismaïl de Meknès (UMI). Je vous présente aujourd'hui mon projet de fin d'études : **CAMPUS Ω**, une plateforme d'analyse énergétique dynamique autour d'un jumeau numérique du campus UM6P Benguerir. Je commencerai par le contexte et la problématique, puis la chaîne MLOps que j'ai construite, avec une démonstration live, avant de conclure sur les limites et les perspectives.

**Ce que je montre :** Slide titre — logos UMI / UM6P, intitulé du mémoire, encadrants et jury.

**Piège à éviter :** Ne pas entrer dans le technique dès la première phrase ; annoncer le plan suffit.

---

## Slide 02 — Plan (6 pills)

**Ce que je dis :**  
Mon exposé suit six blocs, visibles sur cette slide : le contexte général, la problématique et la solution proposée, les technologies utilisées, l'implémentation et la démonstration, les défis et limitations, puis les perspectives et la conclusion. Je vise environ quinze minutes d'exposé, cinq minutes de démo live, puis vos questions. Je ne lis pas les pills : elles servent de fil conducteur pour vous et pour moi.

**Ce que je montre :** Les six pills navy — Contexte · Problématique & Solution · Technologies · Implémentation & Démo · Défis · Perspectives · Conclusion.

**Piège à éviter :** Lire les six intitulés un par un — c'est une perte de temps.

---

## Slide 03 — Contexte général (section)

**Ce que je dis :**  
J'entre dans la première partie : le contexte général. Je situe l'UM6P, le campus de Benguerir, et le périmètre énergétique qui a motivé ce travail.

**Ce que je montre :** Pill section « 01 — Contexte général ».

---

## Slide 04 — 1- Contexte Général · 1-1- Présentation UM6P

**Ce que je dis :**  
L'Université Mohammed VI Polytechnique est un pôle de recherche et d'innovation au Maroc. Le campus de Benguerir concentre plusieurs entités académiques et des infrastructures énergivores. Mon projet s'inscrit dans cette dynamique : comprendre, modéliser et piloter la consommation électrique du campus, dans une logique de smart campus et de durabilité. Cette figure rappelle le cadre organisationnel du groupe UM6P tel que présenté dans mon mémoire.

**Ce que je montre :** Figure `Cadre organisationnel UM6P` — org-chart groupe UM6P.

---

## Slide 05 — 1- Contexte Général · 1-2- Campus Benguerir · départements · 22 salles

**Ce que je dis :**  
Sur le campus de Benguerir, j'ai structuré l'analyse autour de **22 salles** regroupées en **trois pôles** : GU, Science et Engineering. Ce découpage est cohérent avec le dataset et avec les tableaux de bord que je vous montrerai. La météo utilisée dans le modèle est celle de Benguerir — donnée réelle —, ce qui ancre le jumeau dans le contexte local même si les profils de charge ne proviennent pas de compteurs campus live.

**Ce que je montre :** Org-chart `Departemets_um6p_benguerir.png` — trois pôles colorés.

**Piège à éviter :** Si le jury demande « quels départements ? », répondre GU / Science / Engineering avec l'org-chart, pas de liste inventée.

---

## Slide 06 — Problématique & Solution Proposée (section)

**Ce que je dis :**  
Deuxième partie : la problématique et la solution que j'ai proposée. C'est le cœur métier du PFE : pourquoi ce projet, et quelle architecture pour y répondre.

**Ce que je montre :** Pill section « 02 — Problématique & Solution Proposée ».

---

## Slide 07 — Problématique

**Ce que je dis :**  
La question centrale est la suivante : comment mettre en place une plateforme MLOps capable de **prévoir** la charge campus et de **détecter des anomalies**, avec des indicateurs traçables et une gate qualité en CI ? Contrainte majeure : je n'ai pas eu accès à des compteurs UM6P certifiés en temps réel. J'ai travaillé sur un **dataset fourni par l'équipe AIDA**, sous encadrement — environ **385 968** enregistrements bruts — avec une période d'**outage Janvier–Mai 2024** à traiter. Mon objectif modèle était un **WAPE inférieur à 3 %** sur hold-out temporel, après filtrage qualité.

**Ce que je montre :** Point d'interrogation géant « Problématique » — pas de figure dense.

**Piège à éviter :** Ne jamais dire « données certifiées ONEE » ou « compteurs campus live ».

---

## Slide 08 — 2- Problématique & Solution · 1-3- Architecture globale

**Ce que je dis :**  
Ma réponse est une architecture globale en pipeline, alignée sur le chapitre 3 du mémoire. Le flux va de l'IoT — **MQTT via EMQX** — vers **Kafka**, puis une couche **Medallion Bronze–Silver–Gold** en **Parquet** sur **MinIO**, l'entraînement et le registre **MLflow**, le serving **FastAPI**, et enfin l'observabilité **Prometheus / Grafana**, le **Power BI** exécutif et l'assistant **Brain**. C'est une architecture **hybride** : prototype local Docker complet, avec une trajectoire **GCP** documentée pour le déploiement cloud. Les slides 18 et 19 détailleront Phase 1 et Phase 2.

**Ce que je montre :** `smart_campus_global_pipeline.png` — pipeline global ch.3.

---

## Slide 09 — Qualité données — outage Jan–Mai · operational_start = 2024-05-15

**Ce que je dis :**  
Avant tout feature engineering, j'ai traité la qualité des données. Entre janvier et mai 2024, le signal présente une **flatline** — outage documentée. J'ai fixé **`operational_start` au 15 mai 2024** : **3 383 heures** écartées, soit environ **19,3 %** du brut. Sans ce filtre, l'Isolation Forest confondrait l'outage avec des anomalies et la charge moyenne passerait de l'ordre de **6 kW à ~230 kW** — ce qui fausserait tout le reste. Cette décision est documentée et testée dans la CI.

**Ce que je montre :** `05_outage_monthly.png` — courbe mensuelle avec zone outage.

**Piège à éviter :** Minimiser le filtre outage ; le jury peut demander pourquoi le 15/05 exactement — renvoyer au mémoire et à l'EDA.

---

## Slide 10 — Technologies utilisées (section)

**Ce que je dis :**  
Troisième partie : les technologies et les modèles. Je passe de la donnée au machine learning et au MLOps.

**Ce que je montre :** Pill section « 03 — Technologies utilisées ».

---

## Slide 11 — 3- Téchnologies utilisées (grille 4×4)

**Ce que je dis :**  
Voici la stack que j'ai réellement intégrée — seize outils en grille, sans Kubernetes. **Kafka** et **EMQX** pour l'ingestion streaming ; **Python**, **LightGBM**, **MLflow** et **FastAPI** pour le cœur ML ; **Docker** et **GitLab CI** pour l'industrialisation ; **Grafana**, **Prometheus**, **Power BI** pour le pilotage ; **MinIO** et **Parquet** pour le lakehouse Medallion ; **Google Cloud** pour Cloud Run en déploiement manuel ; **LangGraph** pour le Brain multi-agents. Je précise honnêtement : **Notion** sert à l'**export d'audit** Brain, **pas** au RAG documentaire.

**Ce que je montre :** Grille 4×4 — logos Kafka, EMQX, Python, LightGBM, MLflow, FastAPI, Docker, GitLab, Grafana, Power BI, Prometheus, GCP, LangGraph, MinIO, Notion, Parquet.

**Piège à éviter :** Présenter Notion comme base vectorielle du RAG — c'est faux dans le code livré.

---

## Slide 12 — Comparaison — 8 modèles

**Ce que je dis :**  
Pour la prévision de charge, j'ai benchmarké **huit modèles** campus sur le même hold-out temporel, après filtrage outage, avec une **gate CI WAPE strictement inférieure à 3 %**. Cette slide montre le classement complet : baselines statistiques, arbres, boosting, réseaux — tous entraînés sur le même schéma de **23 features** `Um6pFeatures`. Je ne m'arrête pas sur chaque barre : l'essentiel est le **classement relatif**. La slide suivante isolera le **champion**.

**Ce que je montre :** `chart_um6p_model_comparison` — barres WAPE / métriques, hold-out.

**Piège à éviter :** Annoncer le champion LightGBM ici — garder le suspense pour la slide 13.

---

## Slide 13 — Modèle champion — LightGBM

**Ce que je dis :**  
Voici le **vainqueur du benchmark** : **LightGBM**, enregistré dans MLflow sous **`um6p-lightgbm-campus`**, stage **Production**. Les métriques de référence sur hold-out post-outage sont : **WAPE 2,07 %**, **RMSE 6,529 kW**, **R² 0,9603**. Ce modèle respecte la gate **WAPE < 3 %** en CI. C'est lui qui sert par défaut l'API avec `MODEL_KIND=um6p`. La comparaison de la slide précédente justifie ce choix — ce n'est pas un modèle imposé a priori.

**Ce que je montre :** Podium pro — badge CHAMPION, KPIs WAPE / RMSE / R², hero WAPE 2,07 %.

**Piège à éviter :** Dire « erreur sur compteurs réels certifiés » — c'est un jumeau, hold-out temporel sur dataset AIDA.

---

## Slide 14 — Isolation Forest

**Ce que je dis :**  
Pour la détection d'anomalies, j'ai retenu **Isolation Forest**, modèle **non supervisé** — pas de labels terrain campus. Avec une contamination d'environ **1 %**, le modèle remonte **environ 140 événements** sur la période opérationnelle. Je ne prétends pas à un F1 certifié sur site : c'est un **signal d'alerte** complémentaire à la prévision, enregistré sous **`um6p-anomaly-if`** en Production MLflow. En démo, je montrerai la version **v21** du registre.

**Ce que je montre :** `13_isolation_forest.png` — scatter ou timeline anomalies.

**Piège à éviter :** « Détection validée sur labels campus » — il n'y a pas de vérité terrain.

---

## Slide 15 — MLOps — MLflow · WAPE 2.07% · demo live Registry v21

**Ce que je dis :**  
*(Transition démo — ~5 min)*  
J'ouvre la démonstration live. Cette slide statique résume les **22 runs** de l'expérience UM6P-Campus-Energy dans MLflow. Je bascule maintenant sur le navigateur : **http://localhost:5000**. Dans l'onglet **Models**, je montre **`um6p-lightgbm-campus`** en **Production** — WAPE **2,07 %** — puis **`um6p-anomaly-if` version 21**. Je reste sur la **v21** : la v22 est une copie de travail, pas celle que je défends devant vous.

**Ce que je montre :** Slide `um6p_mlflow.png` → **LIVE** http://localhost:5000 → Models → Production + v21.

**Piège à éviter :** Montrer v22 ou confondre Experiments (slide) et Registry (live).

---

## Slide 16 — FastAPI — Serving

**Ce que je dis :**  
Le serving passe par **FastAPI** sur le port **8000**. J'ouvre **http://localhost:8000/docs**. Je peux exécuter **`POST /predict`** avec le schéma **`Um6pFeatures`** — vingt-trois features, sans mélanger le legacy ASHRAE. J'appelle aussi **`POST /anomaly`** et **`GET /drift`** pour montrer que la plateforme expose prévision, anomalies et monitoring drift dans la même API, instrumentée Prometheus.

**Ce que je montre :** Slide `06-ml-api-swagger.png` → **LIVE** http://localhost:8000/docs — `/predict`, `/anomaly`, `/drift`.

**Piège à éviter :** Mélanger schémas `Um6pFeatures` et `AshraeFeatures` — le jury connaît parfois ASHRAE.

---

## Slide 17 — Implémentation & Démonstration (section)

**Ce que je dis :**  
Je poursuis la quatrième partie : implémentation concrète et démonstration. Vous allez voir le déploiement local, la trajectoire cloud, les dashboards décideur, puis le Brain et Grafana.

**Ce que je montre :** Pill section « 04 — Implémentation & Démonstration ».

---

## Slide 18 — 4- Implémentation · 4-1- Solution locale (Phase 1)

**Ce que je dis :**  
La **Phase 1** est mon prototype local entièrement dockerisé : **EMQX** et **Kafka** pour le streaming, **MinIO** Medallion, jobs Python / Spark, **MLflow**, **FastAPI**, **Prometheus**, **Grafana**, avec une boucle de **replay télémétrie** pour la démo jury. C'est la stack que j'ai effectivement fait tourner pour entraîner, enregistrer et servir les modèles que je viens de citer.

**Ce que je montre :** `phase1-prototype-local.png` — diagramme stack Docker local.

---

## Slide 19 — 4- Implémentation · 4-2- Solution Cloud GCP (Phase 2)

**Ce que je dis :**  
La **Phase 2** documente le **mapping hybride** vers GCP : MinIO local ↔ **GCS**, Kafka ↔ **Pub/Sub**, même image API sur **Cloud Run** — déploiement CI **manuel** via GitLab. L'objectif n'est pas de prétendre un campus entièrement cloud aujourd'hui, mais de montrer que l'architecture **scale** et que le contrat MLOps reste identique entre local et cloud.

**Ce que je montre :** `phase2-gcp-cloud.png` — architecture hybride GCP.

**Piège à éviter :** Dire que tout le campus tourne en prod sur GCP — Brain, Grafana, IoT restent locaux dans le PFE.

---

## Slide 20 — 4-3- Démonstration · Executive Overview

**Ce que je dis :**  
Je enchaîne sur les tableaux de bord **Power BI** construits à partir de **`campus_energy_CLEAN.pbix`** et des exports CSV du pipeline. Cette première page **Executive Overview** synthétise les KPIs campus : charge moyenne, répartition par pôle **GU / Science / Engineering**, vue décideur. Les quatre pages proviennent du composite **`dashboards.pdf`** du mémoire — refresh manuel via `export_powerbi_data.py`.

**Ce que je montre :** `dashboards_page_1.png` — KPIs exécutifs Power BI.

---

## Slide 21 — 4-4- Démonstration · Load Trends

**Ce que je dis :**  
La page **Load Trends** compare charge **actuelle versus baseline** sur fenêtre **24 h**, variable **`campus_load_kw`**, en fenêtre replay **août 2024**. Elle illustre la cohérence visuelle entre prévision LightGBM et profil observé sur le jumeau — pas une validation sur compteurs ONEE.

**Ce que je montre :** `dashboards_page_2.png` — courbes actual vs baseline.

---

## Slide 22 — 4-5- Démonstration · Weather & Features

**Ce que je dis :**  
**Weather & Features** croise **température** et **charge**, avec les effets **week-end** et **break period** (`is_break`). On voit pourquoi les features météo Benguerir — température, humidité, interaction `temp_x_humidity` — portent le modèle autant que les lags de charge.

**Ce que je montre :** `dashboards_page_3.png` — scatter / séries météo × charge.

---

## Slide 23 — 4-6- Démonstration · MLOps & Drift

**Ce que je dis :**  
La page **MLOps & Drift** reprend le **WAPE 2,07 %**, la comparaison des **8 modèles**, et surtout le **PSI drift**. Si le PSI apparaît **élevé** — jusqu'à **≈ 6,97** en replay IoT —, je le dis clairement : c'est un **signal de monitoring**, parce que le flux replay **≠** la baseline d'entraînement. Ce n'est **pas** une défaillance du modèle : le **WAPE hold-out reste à 2,07 %**. Avant production réelle, il faudra **re-baseline** sur compteurs autorisés.

**Ce que je montre :** `dashboards_page_4.png` — WAPE, comparaison modèles, jauge PSI, statut API.

**Piège à éviter :** Présenter PSI élevé comme « modèle cassé » — c'est le piège le plus fréquent au jury.

---

## Slide 25 — 4-8- Brain · Pipeline Graph-RAG unifié

**Ce que je dis :**  
J'introduis le **PFE Brain** — port **8091**. Cette slide montre **un pipeline unique** : l'**Orchestrator** classifie la question ; le **Tool Executor** peut appeler **cinq outils MLOps HTTP** (santé/PSI, retrain, audit PDF, charge HorizonX, alerte Slack) ; puis le **Memory Manager** exécute le **RAG hybride** — **MiniLM**, **FlashRank**, **graphe ~28 entités** ; le **Graph Navigator** ajoute un **Mermaid** ; le **Planner** synthétise (**Nemotron** ou **Ollama llama3.2**) ; le **Critic** vérifie l'ancrage avec revise **≤ 2×**. Index **in-memory** ; **Notion ≠ RAG** ; **Qdrant non branché**.

**Ce que je montre :** `brain_unified_pipeline.png` (Eraser) — 6 agents + 5 tools + RAG.

**Piège à éviter :** « Notion Graph-RAG » ou « Qdrant en prod » — non implémenté au boot.

---

## Slide 26 — Brain · Démonstration chat

**Ce que je dis :**  
Je lance la démo live : **http://localhost:8091**. Je pose une question ouverte, par exemple : « Quel est le WAPE du modèle campus et comment est calculé le drift PSI ? » Le flux **SSE** `/query/stream` montre la trace agents en direct ; la réponse cite **`[1]`, `[2]`** depuis la doc indexée. Si le LLM cloud n'est pas disponible, le secours **Ollama llama3.2** répond — comportement documenté dans le README Brain.

**Ce que je montre :** Slide `30_brain_chat_sse.png` → **LIVE** http://localhost:8091 — chat + streaming.

**Piège à éviter :** Inventer une réponse Brain non ancrée — si échec, montrer `/health` et expliquer la config `.env`.

---

## Slide 27 — Grafana

**Ce que je dis :**  
Je clos la démo par **Grafana** sur **http://localhost:3000** — identifiants démo **`admin` / `smarteng123`**. Le dashboard campus agrège les métriques Prometheus de l'API : latence **`/predict`**, santé des targets, signaux ops. C'est la couche **observabilité** qui complète MLflow (modèle) et Power BI (métier).

**Ce que je montre :** `11-grafana-campus-dashboard.png` → **LIVE** http://localhost:3000.

---

## Slide 28 — 5 : Défis & Limitations

**Ce que je dis :**  
Avant de conclure, je résume **quatre limites** honnêtes. Premièrement, le **dataset AIDA** n'est **pas** issu de compteurs campus UM6P live. Deuxièmement, la qualité analytique **dépend** du filtrage outage et du cutoff **15/05/2024**. Troisièmement, l'**agent RAG** repose sur un **index in-memory** et des embeddings cloud optionnels — pas une KB enterprise persistée. Quatrièmement, un **PSI élevé en replay IoT** est un **moniteur**, pas une preuve de régression modèle — le **WAPE 2,07 %** tient sur hold-out.

**Ce que je montre :** Quatre boîtes rouges — texte `DEFIS_ITEMS` du deck.

**Piège à éviter :** S'excuser sans proposer la trajectoire — enchaîner slide 29–30.

---

## Slide 29 — Jumeau numérique — transparence

**Ce que je dis :**  
Cette slide assume la **transparence méthodologique**. Le jumeau combine des **profils ASHRAE cyclés** re-datés et la **météo réelle de Benguerir** — c'est le dataset **AIDA**, pas une certification ONEE. La valeur du PFE est la **chaîne MLOps complète**, prête à recevoir de **futurs flux compteurs** autorisés par l'université, avec re-baseline PSI et réentraînement supervisé.

**Ce que je montre :** `ashrae datset for um6p.png` — timeline / schéma jumeau.

**Piège à éviter :** Minimiser le jumeau — assumez-le, puis montrez la stack prête.

---

## Slide 30 — 6 : Perspectives d'évolution

**Ce que je dis :**  
Les perspectives suivent le mémoire. **Court terme :** branchement **compteurs campus** autorisés, re-baseline drift, réentraînement supervisé. **MLOps :** retrain automatique sur gate WAPE, **Cloud Run** industrialisé, couche **Gold/Delta** continue. **BI & agent :** mesures DAX carbone, **RAG persistant**, orchestration **Airflow**, feature store **Feast** online. **Énergie :** **pilotage charge campus** · exploitation des prévisions horaires.

**Ce que je montre :** Quatre boîtes navy — roadmap post-PFE.

---

## Slide 31 — 7 : Conclusion

**Ce que je dis :**  
Pour conclure en quatre points. J'ai livré une **plateforme MLOps campus** avec LightGBM à **WAPE 2,07 %** et gate CI **< 3 %**. J'ai un **pipeline Medallion local opérationnel** et une **trajectoire GCP** documentée. J'ai intégré **Power BI**, **Grafana** et un **agent multi-agents LangGraph**. La chaîne est **prête** pour une montée progressive vers des **compteurs réels** — du jumeau à la production. Je remercie Pr. Oubelkacem, Pr. Baba, l'équipe AIDA et vous, membres du jury, pour votre attention.

**Ce que je montre :** Quatre boîtes vertes — synthèse `CONCLUSION_ITEMS`.

---

## Slide 32 — Merci · Questions & discussion

**Ce que je dis :**  
Je vous remercie pour votre écoute. Je suis disponible pour vos questions — sur la qualité des données, le choix LightGBM, le PSI, le Brain, ou la démo live si vous souhaitez revoir un endpoint. *(Pause — ne pas combler le silence.)*

**Ce que je montre :** Slide « Merci » — Questions & discussion, sceau WAPE discret.

**Piège à éviter :** Continuer à parler pendant que le jury prépare la première question.

---

## Aide-mémoire Q&R (hors slides)

| Question probable | Réponse courte |
|-------------------|----------------|
| Données réelles ? | Dataset **AIDA** + météo Benguerir ; **pas** compteurs live UM6P. |
| Pourquoi LightGBM ? | **Meilleur WAPE** sur 8 modèles, hold-out post-outage, gate CI. |
| PSI élevé ? | **Moniteur** replay IoT ≠ baseline ; WAPE hold-out **2,07 %** OK. |
| Brain fiable ? | Réponses **citées** `[n]` ; index **in-memory** ; Notion ≠ RAG. |
| Prod aujourd'hui ? | Prototype **local Docker** + Cloud Run **optionnel** CI manuel. |

---

*Script généré pour `build_jury_minimal.py` v8 — 32 slides — CAMPUS Ω.*

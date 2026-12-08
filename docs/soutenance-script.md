# Script oral — Soutenance PFE CAMPUS Ω

**Orateur :** Achraf ER-RAHOUTI  
**Établissement :** Université Moulay Ismaïl de Meknès (UMI) — Master SDIA  
**Projet :** Plateforme d'Analyse Énergétique Dynamique d'un Smart Campus basée sur le Jumeau Numérique et le MLOps  
**Support :** 31 slides — `Presentation_PFE_ACHRAF_ERRAHOUTI_JURY.pptx`  
**Encadrement :** Pr. Ali Oubelkacem (UMI) · Pr. Khalid Baba (UM6P)

---

## Synthèse temporelle

| Métrique | Valeur |
|----------|--------|
| **Mots script oral** | **1 735** (blocs parlés, hors Q&R) |
| **130 wpm** | **13,3 min** |
| **140 wpm** | **12,4 min** |
| **Avec pauses figures / démo live** | **~15–16 min** effectif |

| Phase | Slides | Mots | @ 130 wpm | @ 140 wpm |
|-------|--------|------|-----------|-----------|
| Introduction & contexte | 1 → 5 | 225 | 1,7 min | 1,6 min |
| Problématique & architecture | 6 → 9 | 225 | 1,7 min | 1,6 min |
| Technologies & modèles | 10 → 16 | 384 | 3,0 min | 2,7 min |
| Implémentation & démonstration | 17 → 27 | 552 | 4,2 min | 3,9 min |
| Défis, transparence & clôture | 27 → 31 | 349 | 2,7 min | 2,5 min |
| **Total exposé** | **31 slides** | **1 735** | **13,3 min** | **12,4 min** |

> Cible jury : **15–16 minutes** d'exposé oral effectif (130–140 wpm + pauses sur figures 4, 5, 8, 18–23, 21, 27). Hors démo live interactive et Q&R.

**Chiffres clés à citer tels quels :** WAPE **2,07 %** · RMSE **6,529 kW** · R² **0,9603** · ~**140** événements Isolation Forest · `operational_start` **2024-05-15** · gate CI WAPE **< 3 %** · dataset AIDA **385 968** lignes brutes.

---

--- Slide 1: Plateforme d'Analyse Énergétique Dynamique — Smart Campus · Jumeau Numérique · MLOps ---

**Durée :** ~40 sec

Mesdames, Messieurs les membres du jury, bonjour. Je suis **Achraf ER-RAHOUTI**, candidat au Master Sciences des Données et Intelligence Artificielle à l'**Université Moulay Ismaïl de Meknès**. Aujourd'hui je vous présente mon projet de fin d'études : **Plateforme d'Analyse Énergétique Dynamique d'un Smart Campus basée sur le Jumeau Numérique et le MLOps** — projet **CAMPUS Ω** autour du campus **UM6P Benguerir**. Mon travail est encadré par le **Pr. Ali Oubelkacem** à l'UMI et le **Pr. Khalid Baba** à l'UM6P. Le plan couvre le contexte, la solution technique, la démonstration, puis les limites et perspectives.

---

--- Slide 2: Plan ---

**Durée :** ~30 sec

Voici le fil conducteur en six blocs : **contexte**, **problématique et solution**, **technologies**, **implémentation et démonstration**, **défis et limitations**, puis **perspectives et conclusion**. Comptez environ **quinze à vingt minutes** d'exposé, puis vos questions.

---

--- Slide 3: Contexte général ---

**Durée :** ~8 sec

Je passe au **contexte général**.

---

--- Slide 4: 1- Contexte Général · 1-1- Présentation UM6P ---

**Durée :** ~35 sec

L'**Université Mohammed VI Polytechnique** est un pôle marocain de recherche et d'innovation. Le campus de **Benguerir** concentre plusieurs entités académiques et des infrastructures énergivores. Mon projet s'inscrit dans cette dynamique : comprendre, modéliser et piloter la consommation électrique du campus, dans une logique de smart campus et de durabilité.

---

--- Slide 5: 1- Contexte Général · 1-2- Campus Benguerir · départements · 22 salles ---

**Durée :** ~40 sec

Concrètement, j'ai structuré l'analyse autour de **22 salles** regroupées en **trois pôles** : **GU**, **Science** et **Engineering**. Ce découpage est cohérent avec le dataset et les tableaux de bord que je montrerai ensuite. La météo utilisée dans le modèle est celle de **Benguerir** — une donnée réelle —, ce qui ancre le jumeau dans le contexte local.

---

--- Slide 6: Problématique & Solution Proposée ---

**Durée :** ~8 sec

Je passe à la **problématique** : d'abord le **problème**, puis la **contrainte données**, et enfin ma **réponse**.

---

--- Slide 7: Problématique ---

**Durée :** ~45 sec

La question centrale : comment mettre en place une plateforme MLOps capable de **prévoir** la charge campus et de **détecter des anomalies**, avec des indicateurs traçables et une gate qualité en CI ? Contrainte majeure, je la dis clairement : je n'ai **pas eu accès aux compteurs campus UM6P en temps réel**. J'ai travaillé sur un **dataset fourni par l'équipe AIDA** — environ **385 968 lignes brutes** — avec une période d'**outage de janvier à mai 2024** à traiter. Objectif modèle : **WAPE inférieur à 3 %** sur hold-out temporel.

---

--- Slide 8: Qualité données — outage Jan–Mai · operational_start = 2024-05-15 ---

**Durée :** ~35 sec

**Avant d'annoncer ma solution**, je détaille la contrainte données. Entre janvier et mai 2024, le signal présente une flatline — **outage documentée**. J'ai fixé **`operational_start` au 15 mai 2024** : **3 383 heures** écartées, soit **19 %** du brut. Sans ce filtre, l'Isolation Forest confondrait l'outage avec des anomalies, et la charge moyenne passerait de **~6 kW à ~230 kW** — ce qui fausserait tout le reste. Cette décision est documentée et testée dans la CI.

---

--- Slide 9: Solution proposée · jumeau numérique AIDA + plateforme MLOps campus ---

**Durée :** ~25 sec

**Face à cette problématique**, et avec des données nettoyées, voici ma réponse : une **plateforme MLOps reproductible** — prévision **LightGBM** (gate **WAPE < 3 %**) et **Isolation Forest** pour les anomalies — sur une chaîne **IoT → Medallion → MLflow → FastAPI → observabilité**. Prototype **Docker local**, trajectoire **GCP** documentée. Le **diagramme pipeline complet** arrive en **Partie 4** : vue globale d'abord, puis zoom Phase 1 et Phase 2.

---

--- Slide 10: Technologies utilisées ---

**Durée :** ~8 sec

Je passe aux **technologies** et aux **modèles**.

---

--- Slide 11: 3- Téchnologies utilisées ---

**Durée :** ~45 sec

Voici la stack réellement intégrée — **seize outils** en grille. **Kafka** et **EMQX** pour l'ingestion streaming ; **Python**, **LightGBM**, **MLflow** et **FastAPI** pour le cœur ML ; **Docker** et **GitLab** pour l'industrialisation ; **Grafana**, **Prometheus**, **Power BI** pour le pilotage ; **MinIO** et **Parquet** pour le lakehouse Medallion ; **Google Cloud** pour Cloud Run en déploiement manuel ; **LangGraph** pour le Brain multi-agents. Je précise honnêtement : **Notion** sert à l'**export d'audit** Brain, **pas** au RAG documentaire.

---

--- Slide 12: Comparaison — 8 modèles · Hold-out test · gate CI WAPE < 3 % ---

**Durée :** ~30 sec

Pour la prévision de charge, j'ai benchmarké **huit modèles** campus sur le même **hold-out temporel**, après filtrage outage, avec une **gate CI WAPE strictement inférieure à 3 %**. Tous les algorithmes — baselines statistiques, arbres, boosting — partagent le même schéma de **23 features** `Um6pFeatures`. Cette slide montre le **classement complet** ; la suivante isole le **champion**.

---

--- Slide 13: Modèle champion — LightGBM ---

**Durée :** ~40 sec

Le **vainqueur du benchmark** : **LightGBM**, enregistré dans MLflow sous **`um6p-lightgbm-campus`**, stage **Production**. Métriques hold-out post-outage : **WAPE 2,07 %**, **RMSE 6,529 kW**, **R² 0,9603**. Split temporel **80 / 20**, **23 features**, filtre outage **15/05/2024**. Ce modèle respecte la gate **WAPE < 3 %** en CI — critère retenu car l'erreur relative en kilowatts parle aux gestionnaires énergie. C'est lui qui sert par défaut l'API avec `MODEL_KIND=um6p`.

---

--- Slide 14: Isolation Forest ---

**Durée :** ~30 sec

Pour les anomalies, j'ai retenu **Isolation Forest** — modèle **non supervisé**, sans labels terrain campus. Avec une contamination d'environ **1 %**, le modèle remonte **environ 140 événements** sur la période opérationnelle. Je ne prétends pas à un F1 certifié sur site : c'est un **signal d'alerte** complémentaire à la prévision, enregistré sous **`um6p-anomaly-if`** en Production MLflow.

---

--- Slide 15: MLOps — MLflow · WAPE 2.07% · 22 runs · demo live Registry v21 ---

**Durée :** ~35 sec

Cette slide statique résume les **22 runs** de l'expérience UM6P-Campus-Energy dans MLflow — WAPE, R², RMSE tracés run par run. En live, je bascule sur **http://localhost:5000** : dans l'onglet **Models**, **`um6p-lightgbm-campus`** et **`um6p-anomaly-if` version 21** en **Production**. Je reste sur la **v21** — la v22 est une copie de travail, pas celle que je défends devant vous. MLflow, c'est le contrat MLOps : traçabilité, versioning, promotion en Production.

---

--- Slide 16: FastAPI — Serving ---

**Durée :** ~30 sec

Le serving passe par **FastAPI** sur le port **8000**. J'ouvre **http://localhost:8000/docs** : **`POST /predict`** avec le schéma **`Um6pFeatures`** — vingt-trois features, sans mélanger le legacy ASHRAE —, **`POST /anomaly`** et **`GET /drift`**. Prévision, anomalies et monitoring drift dans la **même API**, instrumentée Prometheus. FastAPI pour la validation Pydantic et la doc Swagger auto-générée.

---

--- Slide 17: Implémentation & Démonstration ---

**Durée :** ~15 sec

Je passe à l'**implémentation** et à la **démonstration**. Pour que ce soit clair, je structure l'architecture en **trois temps** — **Phase 1 locale**, **Phase 2 cloud**, **Phase 3 agent IA/RAG** — puis les tableaux de bord. On commence par la **carte globale**, on **zoome** sur chaque phase, et on revient à la **Phase 3** après Grafana et Power BI.

---

--- Slide 18: 4- Implémentation & Démonstration · 4-1- Architecture globale ---

**Durée :** ~30 sec

**Intro :** Voici la **carte globale** — le même flux, vu à trois niveaux.

| Phase | En une phrase |
|-------|----------------|
| **1 — Local** | Collecte → lakehouse → ML → API → monitoring (**dockerisé, livré**). |
| **2 — Cloud** | Même logique, services **GCP** (**trajectoire** documentée). |
| **3 — Agent** | Copilot doc + actions API (**après** Grafana / Power BI). |

**Clôture :** « Je zoome d'abord sur le **local**, puis le **cloud**. »

---

--- Slide 19: Phase 1 — Pipeline local (dockerisé · livré) ---

**Durée :** ~25 sec

**Oral (court — suivre la flèche du diagramme) :**

> « **Phase 1 — tout tourne en local Docker.** »

1. **Ingestion** — capteurs simulés → **MQTT (EMQX)** → **Kafka**
2. **Données** — **Medallion** Bronze / Silver / Gold → **Parquet** sur **MinIO**
3. **ML** — entraînement **LightGBM** + **Isolation Forest** → registre **MLflow**
4. **Serving** — **FastAPI** `:8000` (`/predict`, `/anomaly`, `/drift`)
5. **Monitoring** — **Prometheus** + **Grafana** (latence, santé API)

**Démo jury :** `docker-compose` + `start_demo.ps1` · replay télémétrie. **C'est le cœur livré du PFE.**

---

--- Slide 20: Phase 2 — Pipeline cloud GCP (hybride · trajectoire) ---

**Durée :** ~20 sec

**Oral (court — même flux, autres services) :**

> « **Phase 2 — même contrat MLOps, autre hébergeur.** Je ne prétends pas un campus 100 % cloud aujourd'hui. »

| Local (Phase 1) | Cloud GCP (Phase 2) |
|-----------------|---------------------|
| MinIO | **GCS** |
| Kafka | **Pub/Sub** |
| Docker local | **Cloud Run** (image API identique) |
| GitLab CI | Job deploy **manuel** |

**Message jury :** architecture **hybride** — prototype local **aujourd'hui**, montée cloud **documentée** sans changer features ni endpoints.

---

--- Slide 21: 4-4- Observabilité · Grafana ---

**Durée :** ~25 sec

Après l'**API FastAPI**, je montre d'abord la couche **observabilité** : **Grafana** agrège les métriques **Prometheus** de l'API — latence **`/predict`**, santé des targets, signaux ops. C'est la vue **technique / MLOps** : le modèle tourne-t-il bien, l'API répond-elle ? Ensuite j'enchaîne sur **Power BI** pour la vue **métier décideur**.

---

--- Slide 22: 4-5- Démonstration · Executive Overview ---

**Durée :** ~25 sec

Les tableaux de bord **Power BI** sont construits à partir de **`campus_energy_CLEAN.pbix`** et des exports CSV du pipeline. Cette page **Executive Overview** synthétise les KPIs campus : charge moyenne, répartition par pôle **GU / Science / Engineering**, vue décideur. Les quatre pages proviennent du composite **`dashboards.pdf`** du mémoire.

---

--- Slide 23: 4-6- Démonstration · Load Trends ---

**Durée :** ~25 sec

La page **Load Trends** compare charge **actuelle versus baseline** sur fenêtre **24 h**, variable **`campus_load_kw`**, en replay **août 2024**. Elle illustre la cohérence visuelle entre prévision LightGBM et profil observé sur le jumeau — pas une validation sur compteurs certifiés, mais une lecture métier utile pour le pilotage.

---

--- Slide 24: 4-7- Démonstration · Weather & Features ---

**Durée :** ~25 sec

La page **Weather & Features** croise **température** et **charge**, avec les effets **week-end** et **break period**. On voit pourquoi les features météo Benguerir — température, humidité, interaction `temp_x_humidity` — portent le modèle autant que les lags de charge. C'est la justification visuelle du feature engineering du mémoire.

---

--- Slide 25: 4-8- Démonstration · MLOps & Drift ---

**Durée :** ~30 sec

La page **MLOps & Drift** reprend le **WAPE 2,07 %**, la comparaison des **8 modèles**, et le **PSI drift**. Si le PSI apparaît **élevé** en replay IoT, je le dis clairement : c'est un **signal de monitoring**, parce que le flux replay **≠** la baseline d'entraînement. Ce n'est **pas** une défaillance du modèle — le **WAPE hold-out reste à 2,07 %**. Avant production réelle, il faudra **re-baseline** sur compteurs autorisés.

---

--- Slide 26: 4- Implémentation & Démonstration · 4-9- Agent · Pipeline Graph-RAG unifié ---

**Durée :** ~40 sec

**Reprise Phase 3 :** On a vu la **Phase 1** opérationnelle, la **Phase 2** documentée, et les **dashboards** Grafana / Power BI. Je passe à la **Phase 3 — agent IA / RAG**.

**Oral :** L'**agent** du projet **explique** la plateforme et peut **interagir** avec la stack MLOps.

Quand je pose une question, le système **classifie** d'abord l'intention. Si je demande une **action** — par exemple l'état du système ou un retrain — il appelle l'**API FastAPI** déjà en place. Sinon, il **cherche** dans la documentation du PFE avec **FlashRank** pour garder les passages les plus pertinents, complétés par un **graphe de connaissances** du projet.

Un **LLM** — **NVIDIA Nemotron** ou **Ollama** en secours — **rédige** la réponse en citant les sources.

Ce n'est **pas** un chatbot générique : c'est un **guide technique** du PFE. Il **n'entraîne pas** le modèle LightGBM. **Notion** = export d'audit seulement, **pas** le RAG documentaire.

---

--- Slide 27: 4- Implémentation & Démonstration · Agent · Démonstration chat ---

**Durée :** ~15 sec

En live, je pose une question — par exemple sur le **WAPE** ou le **drift** — et vous voyez la réponse avec la **trace des agents**.

---

--- Slide 28: 05 — Défis & Limitations ---

**Durée :** ~35 sec

**Intro :** Avant de conclure, je résume **quatre limites assumées** — pas des oublis, des **choix de périmètre**.

**Oral (paraphrase — ne pas lire mot à mot les boîtes) :**

Premièrement, les données viennent du **jumeau AIDA**, pas de compteurs campus UM6P live. Deuxièmement, les analyses reposent sur le **filtrage outage** et le cutoff du **15 mai 2024**. Troisièmement, l’**agent RAG** repose sur un **index in-memory** — adapté au PFE, pas une base de connaissances enterprise. Quatrièmement, un **PSI élevé en replay** est un **signal de moniteur**, pas une preuve de régression : le **WAPE 2,07 %** tient sur hold-out.

**Clôture :** Ce sont des **choix assumés** : la valeur du PFE est la **chaîne MLOps complète**, prête pour des compteurs réels.

**Référence slide (4 boîtes) :**
1. Jumeau AIDA — pas compteurs campus UM6P live.
2. Analyses liées au filtrage outage (cutoff 15/05/2024).
3. Agent RAG : index in-memory · adapté au PFE.
4. PSI élevé en replay = moniteur · WAPE 2,07 % tient.

---

--- Slide 29: 06 — Perspectives d'évolution ---

**Durée :** ~35 sec

**Intro :** **Quatre axes d’évolution** — ce sont des **perspectives post-PFE**, pas des livrables actuels.

**Oral (paraphrase — pointer chaque boîte 1 → 4) :**

Premier axe : brancher les **compteurs réels**, faire un re-baseline PSI, puis un **réentraînement** supervisé. Deuxième axe côté **MLOps** : **retrain automatique**, déploiement **Cloud Run**, couche **Gold/Delta** continue. Troisième axe pour l’**agent** : **Qdrant**, RAG persistant, orchestration **Airflow**, feature store **Feast**. Quatrième axe métier : **exploiter les prévisions** pour le **pilotage de charge** campus.

**Clôture :** Chaque axe **prolonge** un composant déjà livré dans le repo.

**Référence slide (4 boîtes) :**
1. Compteurs réels · re-baseline PSI · réentraînement.
2. MLOps : retrain auto · Cloud Run · Gold/Delta continu.
3. Agent : Qdrant · RAG persistant · Airflow · Feast.
4. Pilotage charge campus · exploitation des prévisions.

---

--- Slide 30: 07 — Conclusion ---

**Durée :** ~35 sec

**Intro :** Pour conclure en **quatre points** :

**Oral (paraphrase — ton confiant) :**

J’ai livré une **plateforme MLOps campus** avec LightGBM à **WAPE 2,07 %** et une gate CI **inférieure à 3 %**. J’ai un **pipeline Medallion local** opérationnel et une **trajectoire GCP** documentée. J’ai intégré **Power BI**, **Grafana** et un **agent multi-agents LangGraph**. La chaîne est **prête** pour une montée progressive vers les **compteurs réels** — du jumeau à la production.

**Remerciements :** Je remercie le **Pr. Oubelkacem**, le **Pr. Baba**, l’équipe **AIDA** et vous, membres du jury, pour votre attention.

**Référence slide (4 boîtes) :**
1. Plateforme MLOps — LightGBM WAPE 2,07 % · gate CI < 3 %.
2. Pipeline Medallion local + trajectoire GCP documentée.
3. Power BI · Grafana · agent multi-agents LangGraph.
4. Chaîne prête pour futurs compteurs réels.

---

--- Slide 31: Merci · Questions & discussion ---

**Durée :** ~20 sec

Je vous remercie pour votre écoute. Je suis disponible pour vos questions — sur la qualité des données, le choix LightGBM, le PSI, le Brain, ou la démo live. *(Pause — laisser le jury prendre la parole.)*

---

## Aide-mémoire Q&R (hors slides)

| Question probable | Réponse courte |
|-------------------|----------------|
| Données réelles ? | Dataset **AIDA** + météo Benguerir ; **pas** compteurs live UM6P. |
| Pourquoi LightGBM ? | **Meilleur WAPE** sur 8 modèles (2,07 %), hold-out temporel, gate CI < 3 %. |
| RF vs XGB vs LGBM ? | Même split ; **boosting** (LGBM/XGB) > **bagging** (RF) ici ; LGBM minimalise WAPE. |
| Split 80/20 ? | **Temporel** 80/20, **sans shuffle** — simule prod ; test = queue sept.–déc. 2025. |
| Shuffle ? | **Mélange aléatoire** des lignes — **interdit** ici (data leakage avec les lags). |
| Pourquoi IF seul ? | **Non supervisé**, pas de labels → pas de benchmark F1 ; ~140 triages (~1 %). |
| Histogramme IF ? | Scores **> 0** = normal ; **< 0** (gauche ligne rouge) = anomalie. |
| 3 phases architecture ? | **P1** local livré · **P2** GCP mapping · **P3** agent RAG (après BI). |
| PSI élevé ? | **Moniteur** replay IoT ≠ baseline ; WAPE hold-out **2,07 %** OK. |
| Agent fiable ? | Réponses **citées** ; index **in-memory** ; Notion ≠ RAG. |
| Prod aujourd'hui ? | Prototype **local Docker** + Cloud Run **optionnel** CI manuel. |

---

*Script généré pour soutenance CAMPUS Ω — 32 slides — source deck `Presentation_PFE_ACHRAF_ERRAHOUTI_JURY.pptx` · build `build_jury_minimal.py`.*

# CAMPUS Ω — Notes orales jury

**Locuteur :** Achraf ER-RAHOUTI  
**Deck à ouvrir :** `deliverables/presentation/soutenance/index.html` (Reveal.js, 11 slides)  
**Lancer le deck :** depuis `deliverables/presentation/soutenance/` → `npx serve . -p 3456` → http://localhost:3456 (`F` plein écran, `S` vue orateur)  
**Mémoire :** `latex_report/` (source de vérité) · **Power BI :** uniquement `campus_energy_CLEAN.pbix`

Ne pas utiliser comme script : `docs/soutenance/JURY_QA_CHEATSHEET.md` et `docs/soutenance/STEP5_SOUTENANCE_GUIDE.md` (XGBoost prod, MAPE &lt; 10 %, GPT-4, 10 modèles, portail Next.js). Ce fichier les remplace.

---

## Durée cible (hypothèse PFE Maroc)

**15 minutes d’exposé + 5 minutes de démo intégrée + 10 minutes de questions.**  
Si le jury impose 12 minutes : couper EDA (slide 5) et Command Center ; garder outage, LightGBM, PSI, démo API.

| Bloc | Minutes | Slides |
|------|---------|--------|
| Accroche + cadre | 2 | 1–4 |
| Data science | 5 | 5–8 |
| MLOps + dashboards | 3 | 9–10 |
| Démo live + conclusion | 5 | 11 + onglets |
| Questions | 10 | — |

**Phrase d’ouverture (15 s, avant slide 2) :**  
« Je présente CAMPUS Oméga : une plateforme de prévision de charge et de détection d’anomalies pour le campus UM6P Benguerir, construite comme un jumeau numérique, pas comme un branchement sur des compteurs physiques. »

---

## Cinq messages à ancrer

1. **Jumeau, pas compteurs.** Profils ASHRAE cyclés + météo réelle Benguerir (Open-Meteo). Pipeline prêt pour des meters futurs.
2. **Champion LightGBM.** WAPE **2,066 %**, RMSE 6,529 kW, R² 0,9603. Gate CI WAPE &lt; 3 %. Huit estimateurs comparés.
3. **Qualité data d’abord.** Outage jan–mai 2024 : **3 383 h** écartées (~19 %). Cutoff `operational_start=2024-05-15`. Gold **13 993** heures.
4. **Boucle MLOps fermée.** Medallion → MLflow Production → FastAPI `MODEL_KIND=um6p` → Prometheus / Grafana / Power BI.
5. **Honnêteté RAG et drift.** Brain = Nemotron 3 Ultra **ou** Ollama llama3.2. Qdrant non câblé. PSI « significant » en replay = moniteur qui marche.

---

## Slide par slide

Phrases à dire à voix haute. Chrono indicatif. **Ne pas lire les tableaux mot à mot.**

### Slide 1 — Titre (20–25 s)

**Titre :** CAMPUS Ω — soutenance PFE

**À dire :**  
« Bonjour. Achraf Er-Rahouti, Master SDIA, Université Moulay Ismail. Stage à l’UM6P Benguerir, encadré par le professeur Ali Oubelkacem et Monsieur Khalid Baba. CAMPUS Oméga est un jumeau numérique énergétique : prévision horaire de charge et détection d’anomalies, industrialisées en MLOps. »

**Ne pas dire :** Kubernetes, GPU, compteurs ONEE, « production campus live ».

---

### Slide 2 — Sommaire (20 s)

**Titre :** Sommaire

**À dire :**  
« Quatre temps. Le contexte. La data science : outage, huit modèles, Isolation Forest. Le MLOps : Medallion, MLflow, FastAPI. Puis les dashboards et une démo courte. »

**Ne pas dire :** détails d’implémentation, liste de ports.

---

### Slide 3 — Contexte (40 s)

**Titre :** Contexte

**À dire :**  
« Les bâtiments pèsent environ quarante pour cent de l’énergie mondiale. Sur un campus, la charge est dynamique : occupation, climatisation, calendrier académique.  
Je n’ai pas eu accès aux compteurs UM6P. J’ai donc construit un jumeau : profils ASHRAE re-datés sur 2024–2025, météo Benguerir réelle.  
Trois cent quatre-vingt-cinq mille relevés horaires bruts. Après filtre d’outage : près de quatorze mille heures Gold. Champion LightGBM, WAPE deux virgule zéro sept pour cent. »

**Ne pas dire :** « données campus certifiées », « relevés UM6P réels », « ONEE ».  
Corriger oralement le texte du slide s’il dit « données campus UM6P » : **jumeau**, pas meters.

**Chiffres :** 385 968 relevés · 3 383 h outage · WAPE 2,07 % · 8 modèles.

---

### Slide 4 — Objectifs (35–40 s)

**Titre :** Objectifs

**À dire :**  
« Trois objectifs. Un : WAPE sous trois pour cent, gate automatique. Deux : anomalies non supervisées, Isolation Forest. Trois : une chaîne reproductible, Docker Compose, CI GitLab, API FastAPI.  
Huit modèles de prévision plus Isolation Forest. Le serving local, ce sont les services Compose, pas un cluster Kubernetes. »

**Ne pas dire :** « dix algorithmes en production », « Feast cloud », « latence ingestion inférieure à cinq minutes certifiée ».  
Si le slide affiche « 10 algorithmes » : dire **huit forecast + IF**.

---

### Slide 5 — EDA (30–40 s)

**Titre :** Partie 1 — EDA

**À dire :**  
« L’EDA montre des cycles jour–nuit et semaine, une corrélation température–charge, et une masse de zéros en début de série. Ces zéros ne sont pas une “économie campus”. C’est un outage capteur du jumeau. Sans les filtrer, Isolation Forest apprend que zéro kilowatt est normal. »

**Ne pas dire :** interprétation métier des pics comme incidents réels UM6P. Pointer les figures, ne pas les décrire une par une.

---

### Slide 6 — Outage (60–70 s) · slide clé

**Titre :** Outage et impact

**À dire :**  
« Janvier à mai 2024 : séries plates à zéro. Je fixe `operational_start` au 15 mai 2024. Trois mille trois cent quatre-vingt-trois heures écartées, environ dix-neuf pour cent.  
Le filtre est **avant** les lags. Sinon on fuit des zéros d’outage dans les features.  
Avant correction, la moyenne des “anomalies” Isolation Forest était autour de six kilowatts. Après : autour de deux cent trente. Les faux positifs de flatline disparaissent. C’est une décision de qualité de données, pas un hyperparamètre. »

**Ne pas dire :** « j’ai jeté des données gênantes pour améliorer le WAPE ». Le WAPE est mesuré **après** cutoff, sur test temporel.

---

### Slide 7 — Modélisation (70–80 s) · slide clé

**Titre :** Modélisation — prévision

**À dire :**  
« Contrat `Um6pFeatures` : vingt-trois variables. Lags une heure, vingt-quatre heures, cent soixante-huit heures. Calendrier cyclique. Météo Benguerir. HDD, CDD.  
Split temporel quatre-vingts / vingt. Pas de shuffle.  
Huit estimateurs sous MLflow. Baseline lag-une-heure : WAPE trois virgule dix-neuf, au-dessus de la gate. LightGBM : deux virgule zéro six six. ExtraTrees et HistGBM sont très proches. XGBoost : deux virgule treize.  
Je sers LightGBM en Production : meilleur WAPE, artefact CPU léger, image Docker. Pas de LSTM en serving : volume horaire modéré, contrainte CPU, reproductibilité MLOps. »

**Ne pas dire :** « XGBoost est le modèle de production », « LSTM WAPE 4,47 % », « MAPE inférieur à dix pour cent comme objectif actuel ».

| Rang | Modèle | WAPE |
|------|--------|------|
| 1 | LightGBM | **2,066 %** |
| 2–3 | ExtraTrees / HistGBM | 2,077 % |
| 4 | XGBoost | 2,130 % |
| 8 | Baseline lag-1h | 3,185 % |

RMSE 6,529 kW · MAE 4,848 kW · R² 0,9603 · registre `um6p-lightgbm-campus`.

---

### Slide 8 — Isolation Forest (35–40 s)

**Titre :** Isolation Forest

**À dire :**  
« Isolation Forest, contamination environ un pour cent. Cent quarante événements sur la fenêtre opérationnelle. Non supervisé : pas de F1 terrain, pas de labels campus. Les alertes valident le scénario jumeau. Une action d’exploitation UM6P exigerait des compteurs réels. »

**Ne pas dire :** « F1 38 % », « détection validée sur incidents campus », « 140 pannes réelles ».

---

### Slide 9 — MLOps (60–70 s) · slide clé

**Titre :** Partie 2 — MLOps

**À dire :**  
« Bronze : ingestion Kafka. Silver : nettoyage et features. Gold : contrat `um6p-features-v1`, treize mille neuf cent quatre-vingt-treize lignes.  
MLflow enregistre les runs. Stage Production : LightGBM campus et Isolation Forest. FastAPI, port 8000, `MODEL_KIND=um6p`. Prometheus scrape `/metrics`. Grafana pour l’ops.  
CI GitLab : validate, test, monitor PSI, train manuel, build, deploy Cloud Run manuel.  
Même image API en local et sur Cloud Run europe-west1. Le cloud prouve le déploiement, pas un campus live. Brain, Grafana, Power BI restent locaux. »

**Ne pas dire :** « Feast / Redis en production », « Qdrant en prod », « Kubernetes GPU », « failover LLM automatique ».  
Si le slide affiche Redis/Feast : « contrat de features local, pas un feature store cloud industrialisé. »

---

### Slide 10 — Dashboards (35–40 s)

**Titre :** Dashboards et expérience

**À dire :**  
« Quatre surfaces. Grafana : latence et santé API. Power BI : quatre pages décideur, fichier `campus_energy_CLEAN` uniquement. Command Center : portail opérationnel. Brain : assistant Graph-RAG, six agents LangGraph, port 8091.  
Le Planner LLM, c’est Nemotron 3 Ultra ou Ollama llama3.2. Pas GPT-4 dans le sélecteur. Retrieval : MiniLM ou Nemotron embed optionnel, plus FlashRank, graphe en mémoire. Qdrant n’est pas branché au démarrage. »

**Ne pas dire :** « Notion est le RAG », « Qdrant en production », « MiniMax / GPT-4o ».

---

### Slide 11 — Démo et conclusion (20 s puis démo)

**Titre :** Démo et conclusion

**À dire avant d’ouvrir les onglets :**  
« Je montre l’API, éventuellement Brain, Grafana, puis Power BI. Perspectives : compteurs UM6P réels, re-baselining PSI, automatisation du retrain. Merci. »

**Ne pas dire :** « Cloud Run est la prod campus », « Feast online déjà en place ».

---

## Séquence démo (4–5 min)

Onglets ouverts **avant** d’entrer (ordre). Script : `powershell -File scripts/start_demo.ps1`.

| # | Service | URL | Quoi montrer | Phrase | Si down |
|---|---------|-----|--------------|--------|---------|
| 1 | FastAPI | http://localhost:8000/docs | `GET /health?validate=true` puis `POST /predict` | « Schéma Um6pFeatures. Inférence LightGBM campus. » | Capture Swagger dans le mémoire ; Cloud Run optionnel : `https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs` |
| 2 | Anomalie | même Swagger | `POST /anomaly` | « Isolation Forest, schéma plus léger, pas le même contrat que /predict. » | Screenshot IF notebook |
| 3 | Drift | `GET /drift` | PSI max ~6,97, statut significant | « Replay IoT ≠ baseline d’entraînement. Le moniteur signale. Ce n’est pas un crash du LightGBM. » | Expliquer les seuils 0,10 / 0,25 sans l’écran |
| 4 | Brain | http://localhost:8091 | Une question : « Les données sont-elles des compteurs réels ? » | « RAG projet + graphe en mémoire. Modèle : Nemotron Ultra ou llama3.2. » | Lire la réponse Q1 ci-dessous |
| 5 | Grafana | http://localhost:3000 | Dashboard campus (`admin` / `smarteng123`) | « Observabilité ops, pas le reporting décideur. » | Prometheus :9090/targets |
| 6 | Power BI | `campus_energy_CLEAN.pbix` | Page Executive : WAPE 2,07 %, 140 anomalies, PSI | « Quatre pages : Executive, MLOps, Drift, IoT. » | Pages déjà capturées `docs/report-screenshots/` |

**Optionnel si le temps reste :** MLflow :5000 (registre Production) · Command Center :5173 · **ne pas** ouvrir un `.pbix` JURY / COMPLETE / FIXED.

**Questions Brain sûres :**  
1. « Les données campus sont-elles réelles ? »  
2. « Pourquoi LightGBM et pas XGBoost ? »  
3. « Que signifie un PSI significatif ? »

Si Brain timeout : répondre soi-même en vingt secondes. Ne pas attendre.

---

## Chiffres à réciter (carte mentale)

| Item | Valeur |
|------|--------|
| Cutoff | 2024-05-15 |
| Outage | 3 383 h (~19,3 %) |
| Gold | 13 993 h |
| Features forecast | 23 (`um6p-features-v1`) |
| WAPE / RMSE / MAE / R² | 2,066 % / 6,529 kW / 4,848 kW / 0,9603 |
| Gate | WAPE &lt; 3 % |
| IF | ~140 événements (~1 %) |
| PSI max replay | ~6,97 (significant) |
| Salles jumeau | 22 |
| Relevés bruts | 385 968 |
| Serving | `MODEL_KIND=um6p`, CPU, Docker Compose |
| Brain UI | Nemotron 3 Ultra · Ollama llama3.2 |
| Impact (scénario, pas audit) | 74–170 kMAD/an · 43–98 t CO₂/an |

---

## 15 questions probables — réponses courtes

Apprendre les deux premières phrases. Le reste si relance.

### 1. Ce sont des compteurs UM6P réels ?

**Non pour la charge électrique.** Pas d’accès meters. **Oui pour la météo** (Open-Meteo Benguerir). Méthode : profils ASHRAE GEP III cyclés sur 2024–2025, 22 salles, 385 968 relevés. Jumeau reproductible, pas substitut à un audit ONEE.

### 2. Le PSI est « significant ». Le modèle est cassé ?

Non. Seuils : &lt; 0,10 stable · 0,10–0,25 modéré · &gt; 0,25 significatif. En démo, le replay IoT n’a pas la même distribution que la baseline Gold. Le moniteur **fait son travail**. Avant meters réels : re-baseliner. Le WAPE 2,066 % reste valide sur le test historique.

### 3. Pourquoi WAPE et pas MAPE ?

Le WAPE divise la somme des erreurs par la somme des charges. Il pénalise moins les heures creuses que le MAPE. Interprétable pour un gestionnaire. Gate CI à 3 %. MAPE reste calculé, il ne décide pas la promotion.

### 4. Pourquoi LightGBM et pas LSTM ?

Volume ~14 000 heures filtrées. Besoin d’un artefact CPU, embarqué Docker, latence serving. Le boosting tabulaire bat ici le deep séquentiel sur le compromis précision–ops. LSTM n’est pas le champion servi. XGBoost est à 2,13 % : proche, mais LightGBM gagne les quatre métriques du benchmark figé.

### 5. Le RAG, c’est vraiment un graphe vectoriel production ?

Honnêtement : six agents LangGraph. Retrieval MiniLM (ou Nemotron embed si clé). FlashRank. Graphe **en mémoire**, ~28 entités. **Qdrant : scaffold, pas branché au boot.** Notion = export audit, pas le RAG. **Pas de failover LLM automatique** (`failover.py` non câblé). Sélecteur : Nemotron 3 Ultra et Ollama llama3.2. Pas GPT-4 dans l’UI.

### 6. Local versus GCP ?

Hybride. Même API FastAPI, même schéma UM6P, même LightGBM. Local : Docker Compose, Kafka, MinIO, Grafana. GCP : Cloud Run (déploiement manuel), cible GCS / Pub/Sub. Le cloud = crédibilité MLOps. La démo jury = stack locale.

### 7. Pourquoi jeter janvier–mai 2024 ?

Outage / mapping jumeau : zéros massifs. Les garder ferait croire à Isolation Forest que 0 kW est normal, et polluerait les lags. Cutoff 15 mai **avant** feature engineering. 3 383 h, ~19 %. Décision documentée, pas un cherry-pick du WAPE.

### 8. Um6pFeatures versus AshraeFeatures ?

Deux contrats Pydantic, `extra=forbid`. UM6P : `load_lag_*`, `doy_*`, `is_break`, `temperature_c` — **pas** `square_feet`. ASHRAE legacy : `lag_*`, `air_temperature`, `square_feet`. Compose force `MODEL_KIND=um6p`. Mélanger → 422. `/anomaly` a encore un troisième schéma.

### 9. Pourquoi pas uniquement la baseline lag-1h ?

WAPE 3,185 % : **au-dessus de la gate 3 %**. Elle échoue aux ruptures (vacances, canicule). LightGBM gagne ~1,1 point WAPE et ~39 % de RMSE. La baseline reste le plancher scientifique obligatoire.

### 10. Isolation Forest : où est le F1 ?

Il n’y en a pas. Pas de labels terrain. Contamination ~1 % = hypothèse de conception. 140 événements sur le jumeau. Perspective : labels meters, seuil adaptatif. Ne pas citer un F1 staging d’une ancienne piste ASHRAE.

### 11. Vous servez XGBoost ou LightGBM ?

**LightGBM** `um6p-lightgbm-campus`. XGBoost reste dans le benchmark (2,130 %). Un override de chemin modèle existe ; le compose par défaut sert LightGBM.

### 12. Feast, Redis, Kubernetes ?

Contrat de features **local** (Pipeline V2, cache online). Pas un Feast cloud industrialisé. Serving = Docker Compose, CPU. Pas de cluster Kubernetes, pas de GPU d’entraînement LightGBM.

### 13. 74 à 170 kMAD d’économies : c’est garanti ?

Non. Scénarios d’impact (3,5 % à 8 % d’optimisation) pour ouvrir le débat. Pas un audit tarifaire ONEE. Le livrable sérieux, c’est la chaîne mesurable, pas la promesse financière.

### 14. Comment éviter la fuite temporelle ?

Split chronologique 80/20. Test = queue (sept.–déc. 2025 dans le protocole). Lags construits **après** filtre outage. Pas de CV shuffle.

### 15. Que manque-t-il pour de la “vraie” exploitation campus ?

Compteurs UM6P. Re-baselining PSI calendaire. Labels d’anomalies. Eventuel feature store online. Fine-tuning LLM hors périmètre. La méthodologie et l’API sont prêtes ; les données campus physiques ne le sont pas encore.

---

## Interdits (pièges fréquents)

| Dire | Ne jamais dire |
|------|----------------|
| Jumeau ASHRAE + météo Benguerir | Compteurs / ONEE / « données certifiées » |
| LightGBM WAPE 2,07 % | XGBoost en production, MAPE &lt; 10 % comme gate actuelle |
| PSI = moniteur actif | « Le modèle a dérivé, la plateforme est en échec » |
| Nemotron Ultra ou llama3.2 | GPT-4, MiniMax comme modèles UI actuels |
| Qdrant non câblé | « Vector DB Qdrant en prod » |
| Docker Compose, Cloud Run optionnel | Kubernetes, GPU, cluster |
| `campus_energy_CLEAN.pbix` | Éditer / ouvrir les `.pbix` scriptés JURY/COMPLETE |
| 8 modèles forecast + IF | 10 modèles en serving |
| Isolation Forest sans F1 | F1 38 %, pannes campus validées |

---

## Check-list veille de soutenance

- [ ] Docker Desktop allumé · `powershell -File scripts/start_demo.ps1`
- [ ] http://localhost:8000/health?validate=true → 200
- [ ] Brain :8091/health · Ollama `llama3.2` **ou** clé NVIDIA réelle
- [ ] Grafana :3000 · Power BI `campus_energy_CLEAN.pbix` ouvert, non modifié
- [ ] Deck Reveal :3456 **ou** PDF exporté en secours
- [ ] Onglets dans l’ordre : Swagger → Brain → Grafana → (MLflow)
- [ ] Ce fichier ouvert sur un second écran
- [ ] Une phrase d’honnêteté jumeau prête si on coupe la démo

**Si tout est down :** slides 6–7–9 + chiffres + Q1/Q2/Q5. La soutenance tient sans live.

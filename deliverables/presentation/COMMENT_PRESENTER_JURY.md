# Comment présenter — jury PFE CAMPUS Ω

**Achraf ER-RAHOUTI** · Deck : `Presentation_PFE_Energie_ACHRAF_ERRAHOUTI.pptx` (16 slides)  
**Durée cible :** 15 min exposé · 5 min démo · 10 min questions  
**Langue :** français (Darija entre parenthèses pour te détendre — tu présentes en français au jury)

> **Règle d’or :** dis la vérité tôt. Jumeau ASHRAE + météo Benguerir, pas compteurs UM6P. LightGBM WAPE 2,066 %. Nemotron ou Ollama seulement. PSI élevé en replay = moniteur OK.

---

## 1. Avant (5 minutes — khlassi l’préparation)

### T−5 min — Stack technique

```powershell
# Depuis la racine du repo
powershell -File scripts/start_demo.ps1 -LocalApi
```

- Docker Desktop **allumé** avant d’arriver (sinon 3tini l’stress f blast).
- Attends les `[OK]` dans le terminal (API, Brain, Grafana).
- Option replay MQTT si tu veux alimenter le drift : ajoute `-Replay`.

**Vérif rapide :**

| Check | URL | Attendu |
|-------|-----|---------|
| API | http://localhost:8000/health?validate=true | 200 |
| Swagger | http://localhost:8000/docs | ouvert |
| Brain | http://localhost:8091/health | 200 |
| Grafana | http://localhost:3000 | login `admin` / `smarteng123` |

### T−3 min — Power BI

- Ouvre **uniquement** `campus_energy_CLEAN.pbix` (Desktop).
- Page **Executive Overview** affichée à l’écran.
- **Ne pas** ouvrir JURY / COMPLETE / FIXED / v2 scriptés.

### T−2 min — Onglets navigateur (dans cet ordre, gauche → droite)

1. **PowerPoint** — deck plein écran (`F5`)
2. http://localhost:8000/docs — Swagger (API)
3. http://localhost:8091 — Brain
4. http://localhost:3000 — Grafana (optionnel si le temps manque)
5. *(Power BI = app Desktop, pas un onglet)*

### T−1 min — Sur toi

- Ce fichier ou `JURY_SPEAKER_NOTES.md` sur **second écran** ou téléphone.
- Eau. Respire. Regarde le jury, pas l’écran (machi l’projecteur houma l’jury).

---

## 2. Posture & timing — table minute par minute

**Total exposé slides 1→13 + 15→16 ≈ 15 min.** Slide 14 = **5 min démo live**. Puis slide 16 → questions.

| Minute | Slide | Titre | Durée | Note |
|--------|-------|-------|-------|------|
| 0:00 | 1 | CAMPUS Ω — titre | 50 s | Accroche + présentation |
| 0:50 | 2 | Sommaire | 50 s | 5 blocs, pas de détails |
| 1:40 | 3 | Contexte | 90 s | **Honnêteté jumeau ici** |
| 3:10 | 4 | Objectifs | 55 s | 8 modèles + IF, pas 10 |
| 4:05 | 5 | EDA — cycles et pôles | 55 s | Pointer la figure, pas lire |
| 5:00 | 6 | Outage — cutoff 15 mai 2024 | 70 s | **Slide clé** — 3 383 h |
| 6:10 | 7 | Modélisation — champion LightGBM | 75 s | **Slide clé** — WAPE 2,066 % |
| 7:25 | 8 | Isolation Forest | 40 s | Pas de F1, ~140 événements |
| 8:05 | 9 | MLOps — chaîne fermée | 65 s | **Slide clé** — diagramme |
| 9:10 | 10 | Power BI — Executive Overview | **90 s** | KPIs + « jumeau, pas meters » |
| 10:40 | 11 | Power BI — tendances et météo | **90 s** | 2 captures, pas mot à mot |
| 12:10 | 12 | Power BI — MLOps & drift | **90 s** | PSI 6,97 = moniteur |
| 13:40 | 13 | Grafana, Command Center, Brain | 55 s | Nemotron / llama3.2 seulement |
| 14:35 | 14 | **Démo live** | **5 min** | Voir section 4 |
| 19:35 | 15 | Bilan et perspectives | 50 s | Livré vs pas encore |
| 20:25 | 16 | Merci | 25 s | « Je suis disponible pour vos questions » |
| 20:50 | — | **Questions jury** | 10 min | — |

**Si le jury impose 12 min :** coupe slide 5 (EDA) et slide 13 (surfaces) ; garde 6, 7, 9, 10, démo API.

---

## 3. Slide par slide — quoi dire, quoi montrer, quoi éviter

### Slide 1 — CAMPUS Ω (titre)

**Dire (2 phrases) :**  
« Bonjour. Achraf Er-Rahouti, Master SDIA, Université Moulay Ismail, stage UM6P Benguerir, encadré par le professeur Ali Oubelkacem et Monsieur Khalid Baba. CAMPUS Oméga est un jumeau numérique énergétique : prévision horaire de charge et détection d’anomalies, industrialisées en MLOps. »

**Pointer :** badge « LightGBM · WAPE 2,07 % · jumeau ASHRAE ».

**Ne pas dire :** compteurs ONEE, production campus live, Kubernetes.

---

### Slide 2 — Sommaire

**Dire :**  
« Cinq temps : contexte et honnêteté du jumeau ; data science avec outage et huit modèles ; MLOps ; quatre pages Power BI ; démo courte et limites. »

**Pointer :** les 5 lignes numérotées.

**Ne pas dire :** liste de ports, détails d’implémentation.

---

### Slide 3 — Contexte

**Dire :**  
« Les bâtiments représentent environ 40 % de l’énergie mondiale. Je n’ai pas eu accès aux compteurs UM6P — j’ai construit un jumeau : profils ASHRAE cyclés sur 2024–2025, météo Benguerir réelle. Trois cent quatre-vingt-cinq mille relevés bruts ; après filtre d’outage, près de quatorze mille heures Gold ; champion LightGBM à WAPE deux virgule zéro sept pour cent. » *(Safi, goultha daba bla ma tbeddel.)*

**Pointer :** les 4 KPI cards (385 968 · 3 383 h · 13 993 h · 2,07 %).

**Ne pas dire :** « données campus certifiées », « relevés UM6P réels ».

---

### Slide 4 — Objectifs

**Dire :**  
« Trois objectifs : WAPE sous trois pour cent avec gate CI ; anomalies non supervisées avec Isolation Forest ; chaîne reproductible Docker Compose, CI GitLab, FastAPI. Huit modèles de prévision plus Isolation Forest — pas dix en serving. »

**Pointer :** carte « Honnêteté » (Brain Nemotron ou Ollama).

**Ne pas dire :** Feast cloud, latence certifiée, GPU cluster.

---

### Slide 5 — EDA — cycles et pôles

**Dire :**  
« L’EDA montre cycles jour–nuit, corrélation température–charge, et une masse de zéros en début de série. Ce ne sont pas des économies campus : c’est l’outage capteur du jumeau. Sans les filtrer, Isolation Forest apprend que zéro kilowatt est normal. »

**Pointer :** courbes pôles / météo à gauche ; encadré « Lecture » à droite.

**Ne pas dire :** interpréter chaque pic comme incident réel UM6P.

---

### Slide 6 — Outage — cutoff 15 mai 2024

**Dire :**  
« Janvier à mai 2024 : séries plates à zéro. Je fixe `operational_start` au 15 mai 2024 — trois mille trois cent quatre-vingt-trois heures écartées, environ dix-neuf pour cent. Le filtre est **avant** les lags. Avant correction, la moyenne des anomalies IF était six kilowatts ; après, deux cent trente. C’est une décision qualité data, pas un hyperparamètre pour tricher le WAPE. »

**Pointer :** graphique mensuel ; KPI « 6 → 230 kW ».

**Ne pas dire :** « j’ai jeté des données pour améliorer le score ».

---

### Slide 7 — Modélisation — champion LightGBM

**Dire :**  
« Contrat Um6pFeatures, vingt-trois variables : lags une, vingt-quatre et cent soixante-huit heures, calendrier cyclique, météo Benguerir, HDD et CDD. Split temporel quatre-vingts / vingt, pas de shuffle. LightGBM : WAPE deux virgule zéro six six — Production. XGBoost à deux virgule treize : benchmark, pas le serving. Baseline lag une heure : trois virgule dix-neuf, au-dessus de la gate trois pour cent. »

**Pointer :** ligne 1 du tableau (LightGBM en orange).

**Ne pas dire :** XGBoost en production, LSTM servi, MAPE comme gate.

---

### Slide 8 — Isolation Forest

**Dire :**  
« Isolation Forest, contamination environ un pour cent, cent quarante événements sur la fenêtre opérationnelle. Non supervisé : pas de F1 terrain, pas de labels campus. Les alertes valident le scénario jumeau ; une action d’exploitation UM6P exigerait des compteurs réels. »

**Pointer :** scatter IF ; KPI « ~140 » et « Sans F1 ».

**Ne pas dire :** « cent quarante pannes réelles », F1 38 %.

---

### Slide 9 — MLOps — chaîne fermée

**Dire :**  
« Bronze Kafka, Silver features, Gold contrat um6p-features-v1, treize mille neuf cent quatre-vingt-treize lignes. MLflow Production : LightGBM campus et Isolation Forest. FastAPI port 8000, `MODEL_KIND=um6p`. CI GitLab : validate, test, monitor PSI, train manuel, deploy Cloud Run manuel. Même image API local et cloud — le cloud prouve le déploiement, pas un campus live. »

**Pointer :** diagramme pipeline (Kafka → Gold → MLflow → API).

**Ne pas dire :** Qdrant en prod, failover LLM auto, Kubernetes GPU.

---

### Slide 10 — Power BI — Executive Overview

**Dire (90 s) :**  
« Quatre pages décideur dans `campus_energy_CLEAN` uniquement. Ici, Executive : pic trois cent vingt-quatre kilowatts, moyenne deux cent vingt-trois, quatorze mille heures Gold. Répartition pôles GU, Engineering, Science — mix reconstruit depuis le jumeau ASHRAE, pas mesuré par département sur meters réels. »

**Pointer :** courbe charge, KPI WAPE, répartition pôles.

**Ne pas dire :** DirectQuery campus live, audit ONEE.

---

### Slide 11 — Power BI — tendances et météo

**Dire (90 s) :**  
« Load Trends compare la charge au lag vingt-quatre heures — le plancher naïf. Weather and Features montre température, degrés-jours, effet week-end et pauses académiques : ce sont les leviers du contrat Um6pFeatures. Refresh via export CSV, pas un branchement live campus. »

**Pointer :** capture gauche (trends) puis droite (météo).

**Ne pas dire :** lire chaque légende mot à mot.

---

### Slide 12 — Power BI — MLOps & drift

**Dire (90 s) :**  
« Page MLOps : WAPE production deux virgule zéro sept pour cent, R² zéro virgule quatre-vingt-seize, huit modèles classés. PSI six virgule quatre-vingt-dix-sept en replay IoT : statut significant — le moniteur signale une distribution différente du Gold d’entraînement. Ce n’est pas une panne du LightGBM ; avant meters réels, on re-baseline. Seuils : zéro virgule dix, zéro virgule vingt-cinq. »

**Pointer :** jauge PSI ; encadré « Trois lectures ».

**Ne pas dire :** « le modèle a dérivé, la plateforme est en échec ».

---

### Slide 13 — Grafana, Command Center, Brain

**Dire :**  
« Trois surfaces ops. Grafana : latence et santé API — pas le reporting décideur. Command Center : santé live de la chaîne. Brain : Graph-RAG, six agents LangGraph. Planner LLM : Nemotron 3 Ultra ou Ollama llama3.2. Retrieval MiniLM ou Nemotron embed, FlashRank, graphe en mémoire. Qdrant non branché. »

**Pointer :** les 3 captures ; bandeau Nemotron / Ollama en bas.

**Ne pas dire :** GPT-4, Notion = RAG, Qdrant en production.

---

### Slide 14 — Démo live

**Dire avant de quitter le plein écran :**  
« Je passe à la démo : API, drift, Brain, puis retour Power BI Executive si le temps le permet. »

→ Voir **section 4** (5 min). Ne lis pas le tableau ligne par ligne.

---

### Slide 15 — Bilan et perspectives

**Dire :**  
« Livré : jumeau documenté, cutoff 15 mai, LightGBM gate CI, IF cent quarante événements sans F1, API Compose, quatre pages Power BI. Pas encore : compteurs UM6P, re-baselining PSI, labels d’anomalies, feature store online. Les soixante-quatorze à cent soixante-dix kMAD : scénario d’impact, pas audit tarifaire. »

**Pointer :** colonne verte « Livré » puis orange « Pas encore ».

**Ne pas dire :** promesse d’économies garantie.

---

### Slide 16 — Merci

**Dire :**  
« Merci pour votre attention. Je reste disponible pour vos questions — jumeau versus meters, PSI, choix LightGBM, RAG. » *(Baraka llah fikom.)*

**Ne pas dire :** partir sans inviter aux questions.

---

## 4. Script démo (5 minutes)

**Ordre strict** — une action = une phrase. Si un service est down, passe au fallback sans t’excuser longtemps (machi match d’football).

| # | Temps | Action | Phrase à dire | Fallback |
|---|-------|--------|---------------|----------|
| 1 | 0:00 | Swagger → `GET /health?validate=true` | « Health OK avec validation predict — le modèle LightGBM répond. » | Capture mémoire ou Cloud Run : https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs |
| 2 | 1:00 | `POST /predict` — exemple Um6pFeatures | « Schéma Um6pFeatures, vingt-trois colonnes, pas de `square_feet` ASHRAE. Inférence campus. » | Lire le JSON exemple dans Swagger sans exécuter |
| 3 | 2:00 | `GET /drift` | « PSI max environ six virgule quatre-vingt-dix-sept, significant. Replay IoT ≠ baseline Gold — le moniteur travaille. » | Expliquer seuils 0,10 / 0,25 sans l’écran |
| 4 | 3:00 | Brain :8091 → **model picker** + question | « Modèles disponibles : Nemotron 3 Ultra ou Ollama llama3.2. Question : “Les données sont-elles des compteurs réels ?” » | Répondre toi-même en 20 s : « Non, jumeau ASHRAE + météo Benguerir. » |
| 5 | 4:00 | Power BI → page **Executive** | « Retour décideur : WAPE deux virgule zéro sept, cent quarante anomalies, quatre pages CLEAN. » | Slides 10–12 déjà montrées |

**Option si le temps reste (+30 s) :** `POST /anomaly` — « Isolation Forest, schéma distinct de /predict. »

**Si tout est down :** slides 6, 7, 9, 12 + chiffres à voix haute. La soutenance tient sans live *(ma kaynch l’mouchkil, l’contenu kayfi)*.

---

## 5. Phrases clés — à mémoriser

### Ouverture (avant slide 2)
« Je présente CAMPUS Oméga : une plateforme de prévision de charge et de détection d’anomalies pour le campus UM6P Benguerir, construite comme un **jumeau numérique**, pas comme un branchement sur des compteurs physiques. »

### Transition data → MLOps (slide 8 → 9)
« Le modèle seul ne suffit pas : j’ai industrialisé la chaîne — Medallion, MLflow Production, FastAPI, monitoring PSI — pour que le campus puisse brancher de vrais meters demain sans tout refaire. »

### Honnêteté jumeau (slide 3 ou si question surprise)
« La charge électrique vient d’un jumeau ASHRAE GEP III cyclé ; la météo, elle, est réelle à Benguerir. Ce n’est pas un audit ONEE — c’est une méthodologie reproductible en attendant les compteurs. » *(Sdit l’7a9, ma tkhafch.)*

### Clôture (slide 16)
« Merci pour votre attention. Je suis disponible pour vos questions. »

---

## 6. Cinq pièges jury — réponse en une ligne

| Piège | Réponse |
|-------|---------|
| « Ce sont des compteurs UM6P ? » | **Non** pour la charge — jumeau ASHRAE + météo Open-Meteo Benguerir ; **oui** pour la météo réelle. |
| « PSI significant = modèle cassé ? » | **Non** — replay IoT ≠ distribution Gold ; moniteur actif ; WAPE 2,066 % valide sur test historique ; re-baseline avant meters. |
| « Pourquoi LightGBM et pas XGBoost / LSTM ? » | LightGBM **meilleur WAPE** (2,066 % vs 2,130 %), artefact CPU Docker ; LSTM hors serving (volume + ops). |
| « Brain / RAG en production ? » | Six agents LangGraph ; **Nemotron 3 Ultra ou Ollama llama3.2** ; graphe en mémoire ; **Qdrant non câblé** ; pas GPT-4. |
| « Pourquoi couper janvier–mai 2024 ? » | Outage jumeau (zéros) ; filtre **avant** lags ; 3 383 h (~19 %) ; sinon IF apprend que 0 kW est normal — qualité data, pas cherry-pick. |

---

## 7. Corps, voix, stress

| Faire | Éviter |
|-------|--------|
| Regarder **le jury** 2–3 secondes par personne, puis revenir au slide | Lire le slide mot à mot *(kayban robot)* |
| **Pause 1 s** après chaque chiffre clé (2,066 % · 3 383 h · 140) | Parler vite pour « finir dans les temps » |
| Main libre : **pointer** KPI, tableau LightGBM, PSI | Tourner le dos au jury vers l’écran |
| Si tu bloques : respire, dis « je reformule » — 5 s max | Inventer F1, compteurs, ou GPT-4 |
| Démo down : calme, slides + chiffres — le jury teste ta **maîtrise**, pas Docker | T’excuser 2 minutes *(kaywlli l’waqt)* |

**Mantra avant d’entrer :** *Jumeau honnête · LightGBM 2,066 % · PSI = moniteur · Nemotron ou Ollama · Merci, questions.*

---

*Aligné avec `JURY_SPEAKER_NOTES.md`, `FEATURES_METRICS_MODELS.md`, deck 16 slides `Presentation_PFE_Energie_ACHRAF_ERRAHOUTI.pptx`.*

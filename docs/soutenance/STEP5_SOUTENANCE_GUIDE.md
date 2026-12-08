# Step 5 — Guide soutenance (5–8 min live + 20–30 min questions)

**Étudiant :** Achraf ER-RAHOUTI · UMI/UM6P · PFE 2025–2026  
**Présentation :** `deliverables/presentation/Presentation_PFE_Energie.pptx` (38 slides)  
**Mémoire :** `platform/memoire/main.pdf`

---

## Avant le jour J (30 min avant)

```powershell
powershell -File scripts/step5_soutenance_prep.ps1 -Replay
```

Onglets navigateur à ouvrir **dans cet ordre** :

1. http://localhost:3000
2. http://localhost:8888/dashboard.html
3. http://localhost:8091
4. (backup) http://localhost:8000/docs

Fermer notifications, mode plein écran (F11), zoom 100 %.

---

## Script minute par minute (demo live)

### 0:00 — Introduction (slides 1–3) · ~1 min

**À dire :**
> « Mon PFE vise une plateforme intelligente de prédiction et d'optimisation énergétique pour le campus UM6P Benguerir. Objectifs : MAPE < 10 %, latence ingestion < 5 min, automatisation si charge > 90 %. Faute de compteurs réels, j'ai construit un jumeau numérique ASHRAE + météo Benguerir — 22 salles, 385 968 points. »

**Slide clé :** objectifs mesurables + questions de recherche (Q1 pipeline, Q2 ML/MLOps, Q3 restitution).

---

### 1:00 — Architecture (slides 4–8) · ~1 min

**À dire :**
> « Trois pipelines : Data Engineering (MQTT/Kafka/Spark/Delta), AI Engineering (10 modèles, XGBoost prod, MLflow, FastAPI), Analytics & IoT (HorizonX, Grafana, Power BI). Architecture Medallion Bronze → Silver → Gold avec 24 features. »

**Ne pas s'attarder** sur le détail Kafka — le jury veut voir que c'est cohérent et industrialisé.

---

### 2:00 — Portail Smart Campus Hub · ~30 sec

**URL :** http://localhost:3000

**À faire :**
- Scroller brièvement sur l'objectif du projet
- Montrer les badges de santé des services (tous verts)
- Cliquer le widget support → lien chatbot (sans y aller tout de suite)

**À dire :**
> « Portail Next.js qui centralise tous les outils et vérifie la stack en live — c'est le point d'entrée opérationnel du projet. »

---

### 2:30 — HorizonX IoT dashboard · ~2 min ⭐ cœur de la démo

**URL :** http://localhost:8888/dashboard.html

**À faire :**
1. Montrer le compteur MQTT (messages, 22 salles actives)
2. Zoomer sur une salle (GU, Science ou Engineering)
3. Montrer courbe puissance + température Benguerir
4. Mentionner le replay 1 jour (`demo_one_day_um6p.ps1`)

**À dire :**
> « HorizonX consomme le flux MQTT EMQX en temps réel. Chaque salle publie toutes les 2 secondes pendant le replay. La météo est réelle (Open-Meteo Benguerir), les profils de charge viennent d'ASHRAE cyclés sur 2024–2025. Ce n'est pas un dashboard statique — c'est un jumeau numérique live. »

**Si MQTT = 0 messages :** relancer `-Replay` avant la soutenance.

---

### 4:30 — Campus Energy Advisor (chatbot) · ~2 min ⭐

**URL :** http://localhost:8091

**À faire :**
1. Cliquer **« Pourquoi XGBoost ? »** (ou Analyses approfondies → ML)
2. Laisser le Graph-RAG répondre (Memory → Analyst → Verifier)
3. Montrer les citations sources
4. (Optionnel) **Exporter détails** → PDF énergie avec budget MAD

**À dire :**
> « Le chatbot est un Graph-RAG multi-agent indexé sur toute la doc du monorepo. Il répond aux questions ouvertes du jury avec vérification des sources — complément aux dashboards quantitatifs. »

**Question backup si LLM lent :** « Expliquez le jumeau numérique ASHRAE » (préchargé dans le pack).

---

### 6:30 — Résultats ML (slides modèles) · ~1 min

**Revenir aux slides** (pas live).

**À dire :**
> « 10 modèles comparés en validation croisée temporelle. Persistence à 7,5 % MAPE — baseline forte. XGBoost ~8 % en production pour 3 ms d'inférence. LSTM WAPE 4,47 % pour horizon long. Anomalies : F1 38 % en staging, gate production 75 % — perspective. »

**Chiffres à retenir :** 7,5 % · 8 % · 4,47 % · 38,1 % F1 staging.

---

### 7:30 — Conclusion · ~30 sec

**À dire :**
> « Contributions : jumeau UM6P reproductible, pipeline Medallion industrialisé, restitution triple (portail + dashboards + chatbot). Perspectives : compteurs réels, gate anomalies production, étude MAD — 170 000 MAD/an d'économie potentielle à 8 %. Merci. »

---

## Plan slides (38) — focus soutenance

| Bloc | Slides | Priorité |
|------|--------|----------|
| Intro + contexte | 01–03 | Must |
| Architecture 3 pipelines | 04–08 | Must |
| Jumeau UM6P / dataset | 09–12 | Must |
| 10 modèles + heatmap | 13–20 | Must (1 slide suffit live) |
| IoT + HorizonX screenshot | 21–24 | Must |
| Cloud GCP + MLOps | 25–30 | Si question |
| Power BI / MAD | 31–33 | Mention |
| Conclusion + perspectives | 34–38 | Must |

**Slides à ne pas manquer :** architecture, heatmap 10 modèles, screenshot HorizonX, conclusion.

---

## Plan B — pannes

| Problème | Action |
|----------|--------|
| Portal :3000 down | Montrer screenshot `portal_home.png` |
| HorizonX :8888 down | `docker start docker-emqx-1` + relancer dashboard ; screenshot `horizonx_um6p_dashboard.png` |
| Chatbot :8091 down | Screenshot `chatbot_campus_advisor.png` + lire réponse préparée du cheatsheet |
| FastAPI down | Ignorer (optionnel) |
| Projecteur / réseau | PDF slides + screenshots dans `assets/screenshots/` |

---

## Répétition (2–3 fois)

1. **Run 1 :** avec script sous les yeux, chronométrer
2. **Run 2 :** sans script, corriger timing
3. **Run 3 :** simuler 3 questions jury depuis `JURY_QA_CHEATSHEET.md`

Objectif : demo live **≤ 8 min**, marge 2 min pour imprévu.

---

## Livrables à avoir sur clé USB

- [ ] `Presentation_PFE_Energie.pptx`
- [ ] `platform/memoire/main.pdf`
- [ ] `deliverables/reports/rapport_avancement.pdf`
- [ ] Dossier `assets/screenshots/` (backup)
- [ ] Ce guide + `JURY_QA_CHEATSHEET.md`

---

## Commandes utiles

```powershell
# Prep complete (stack + replay + checklist)
powershell -File scripts/step5_soutenance_prep.ps1 -Replay

# Regenerer slides (si figures mises a jour)
powershell -File scripts/soutenance_ready.ps1
```

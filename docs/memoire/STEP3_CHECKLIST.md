# Step 3 — Mémoire PFE (août 2026)

Guide de rédaction et checklist pour finaliser le mémoire à partir du rapport d'avancement et du code existant.

**Auteur :** Achraf ER-RAHOUTI  
**Source LaTeX :** `platform/memoire/`  
**Rapport intermédiaire :** `deliverables/reports/rapport_avancement.pdf` (28 p.)  
**Screenshots :** `assets/screenshots/` (Step 2)

---

## Commandes rapides

```powershell
# Vérifier la stack demo (Step 1)
powershell -File scripts/demo_live_stack.ps1

# Captures écran (Step 2)
powershell -File scripts/step2_capture_screenshots.ps1

# Compiler le mémoire (Step 3)
powershell -File scripts/step3_memoire_build.ps1
```

---

## Structure du mémoire (11 chapitres)

| Chapitre | Fichier | Statut | Action août |
|----------|---------|--------|-------------|
| Garde | `00_garde.tex` | Partiel | Noms encadrant + jury |
| Remerciements | `01_remerciements.tex` | Template | Personnaliser |
| Résumé FR / Abstract EN | `02_resume.tex` | Template | MAPE 8,3 %, jumeau UM6P |
| 1 — Introduction | `03_introduction.tex` | Rédigé | Relire Q1–Q3 |
| 2 — État de l'art | `04_etat_art.tex` | Rédigé | +2 refs récentes |
| 3 — Architecture | `05_architecture.tex` | Rédigé | Fig. HorizonX OK |
| 4 — Data Engineering | `06_data_engineering.tex` | Rédigé | Vérifier extraits code |
| 5 — AI Engineering | `07_ai_engineering.tex` | Rédigé | MLflow + XGBoost prod |
| 6 — Analytics & Résultats | `08_analytics.tex` | Rédigé | Sync métriques réelles |
| 7 — Cloud GCP | `10_cloud_gcp.tex` | Rédigé | Screenshots GCP |
| 8 — **Restitution (NEW)** | `11_restitution_portail.tex` | **Nouveau** | Portal + chatbot |
| Conclusion | `09_conclusion.tex` | Rédigé | Perspectives MAD |

---

## Priorités août (ordre recommandé)

### Semaine 1 — Personnalisation
- [ ] `00_garde.tex` : encadrant, jury, logo UM6P
- [ ] `01_remerciements.tex` : noms réels
- [ ] `02_resume.tex` : abstract bilingue avec chiffres finaux

### Semaine 2 — Alignement contenu / code
- [ ] `08_analytics.tex` : tableau modèles = `DESCRIPTION_PROJET.md` (10 algos, Persistence 7,5 %)
- [ ] `11_restitution_portail.tex` : parcours demo 5–8 min (déjà rédigé)
- [ ] Insérer figures Step 2 : `portal_home.png`, `chatbot_campus_advisor.png`

### Semaine 3 — Cohérence jury
- [ ] Relire conclusion vs limites (pas de compteurs réels, jumeau ASHRAE)
- [ ] Vérifier que le chatbot et le portail ne mentionnent pas « mode jury »
- [ ] `references.bib` : compléter si besoin

### Semaine 4 — PDF final
- [ ] `step3_memoire_build.ps1` sans erreur LaTeX
- [ ] Relecture orthographe (Antidote / LanguageTool)
- [ ] Export PDF + dépôt encadrant

---

## Mapping rapport → mémoire

Le rapport d'avancement couvre déjà ~70 % du mémoire. Réutiliser :

| Section rapport | Chapitre mémoire |
|-----------------|------------------|
| Contexte + objectifs | Ch. 1 Introduction |
| Medallion Bronze/Silver/Gold | Ch. 4 Data Engineering |
| 10 modèles ML + heatmap | Ch. 6 Analytics |
| Jumeau UM6P + HorizonX | Ch. 3 Architecture + Ch. 6 |
| GCP Cloud Run + GCS | Ch. 7 Cloud GCP |
| *(nouveau)* Portal + chatbot | Ch. 8 Restitution |

Copier les figures depuis `assets/figures/` et `assets/screenshots/` — `\graphicspath` est déjà configuré dans `main.tex`.

---

## Métriques à garder cohérentes partout

| Métrique | Valeur | Où |
|----------|--------|-----|
| MAPE XGBoost prod. | ~8 % | Intro, Analytics, Résumé |
| MAPE Persistence | 7,5 % | Analytics (baseline) |
| LSTM WAPE | 4,47 % | Analytics (horizon long) |
| Jumeau UM6P | 385 968 points, 22 salles | Intro, Restitution |
| Anomalies ONNX F1 | 38,1 % (staging) | Conclusion limites |
| Latence ingestion | < 5 min | Intro objectif 2 |

---

## Parcours soutenance (5–8 min) — à décrire en Ch. 8

1. **Portail** `localhost:3000` — objectif projet, liens outils  
2. **HorizonX** `localhost:8888` — MQTT live, 22 salles Benguerir  
3. **Chatbot** `localhost:8091` — question Graph-RAG + export PDF  
4. *(optionnel)* **FastAPI** `localhost:8000/docs` — POST `/predict`

Replay IoT avant demo :
```powershell
powershell -File scripts/demo_live_stack.ps1 -Replay
```

---

## Optionnel (Step 4)

- Étude économique MAD (Power BI Vue 4)
- Gate production anomalies F1 ≥ 75 %
- Git commit + push remote
- Regénération slides : `scripts/soutenance_ready.ps1`

---

## Dépannage LaTeX

| Erreur | Solution |
|--------|----------|
| `logo_um6p.png` not found | Copier logo dans `assets/logos/` |
| `biber` missing | MiKTeX : installer package `biber` |
| Figure too large | Réduire avec `[width=0.88\textwidth]` |
| Bibliographie vide | `biber main` puis 2× `pdflatex` |

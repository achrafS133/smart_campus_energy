# Step 4 — Gaps optionnels (juillet–août 2026)

Complète le mémoire et la soutenance avec les éléments non bloquants du projet.

---

## Commande unique

```powershell
powershell -File scripts/step4_optional_gaps.ps1
```

---

## 4a — Étude économique (MAD)

**Script :** `scripts/generate_economic_study_mad.py`

| Sortie | Usage |
|--------|--------|
| `deliverables/reports/economic_study_mad.md` | Lecture rapide, slides |
| `deliverables/reports/economic_study_mad.json` | Chatbot / API |
| `deliverables/reports/economic_study_mad_snippet.tex` | Coller dans Ch. 6 ou Conclusion |

**Hypothèses documentées :**
- Tarif : **1,10 MAD/kWh** (référence ONEE BT — à valider avec encadrant)
- Optimisation : **8 %** (objectif projet, règles Gold)
- Source : jumeau UM6P (`um6p_hourly_timeline.csv`)

**Power BI :** réutiliser la Vue 4 « Impact coût » avec les mêmes chiffres.

---

## 4b — Gate détecteur d'anomalies

| Gate | Seuil F1 | Statut actuel |
|------|----------|---------------|
| Staging (export ONNX) | ≥ 35 % | **OK** (38,1 %) |
| Production | ≥ 75 % | **Non atteint** |

Fichier : `apps/iot-edge/metrics/anomaly_metrics.json`

**Pour le jury :** présenter le modèle en **staging** ; la calibration F1 est une **perspective** (SMOTE, seuil adaptatif, labels réels campus).

Réentraîner :
```powershell
cd apps/iot-edge
python -m src.ml.pipeline.trainer --model anomaly_detector
```

---

## 4c — Git + remote

Le dépôt local n'a **pas encore de commit** (juillet 2026).

**Avant le premier commit :**
1. Vérifier `.gitignore` (`.env`, `*.onnx`, gros CSV déjà exclus)
2. Ne **jamais** committer `.env` ou clés GCP

**Quand vous êtes prêt :**
```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
git init
git add .
git status   # relire la liste
git commit -m "feat: Smart Campus Energy PFE — stack demo, memoire, ML/IoT"
git remote add origin https://gitlab.com/<user>/pfe-smart-campus.git
git push -u origin master
```

Utiliser GitLab (convention UMI/UM6P) ou GitHub selon consigne encadrant.

---

## 4d — Intégration mémoire

1. Ouvrir `deliverables/reports/economic_study_mad_snippet.tex`
2. Coller dans `platform/memoire/chapters/08_analytics.tex` (section Power BI) ou `09_conclusion.tex`
3. Recompiler : `powershell -File scripts/step3_memoire_build.ps1`

---

## Checklist Step 4

- [ ] `step4_optional_gaps.ps1` exécuté sans erreur
- [ ] Snippet MAD inséré dans le mémoire
- [ ] Anomaly F1 mentionné comme limite + perspective
- [ ] Premier commit git + remote (si exigé par l'école)
- [ ] Step 5 : répétition soutenance 5–8 min

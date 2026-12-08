# Fiche orale — Features, métriques, modèles, matrices

**CAMPUS Ω** · Achraf ER-RAHOUTI · jumeau numérique UM6P Benguerir  
**Usage :** dire ça au jury. Chaque bloc = 20–40 s. Les chiffres viennent du dépôt, pas d’un cours générique.

**Sources :** `feature_contract.py` (`um6p-features-v1`) · `um6p_preprocessing.py` · `serving/main.py` (`Um6pFeatures` / `AnomalyFeatures`) · `train_um6p_forecast.py` · `train_um6p_anomaly.py` · `latex_report/chapters/chapitre3.tex` · `ch4_mlops_models.tex` · artefacts `um6p_model_comparison.csv`

**Phrase d’honnêteté (à dire tôt) :**  
« Les résultats portent sur un **jumeau** : profils ASHRAE GEP III cyclés + météo réelle Open-Meteo Benguerir. Ce ne sont **pas** des compteurs campus certifiés. Le schéma servi est **Um6pFeatures**, jamais AshraeFeatures (`square_feet`). »

---

## 0. Ce que le modèle voit vraiment

| Contrat | Compte | Rôle |
|---|---|---|
| Cible | `campus_load_kw` | Charge horaire agrégée du campus (kW) |
| Prévision | **23** colonnes `Um6pFeatures` | Entrées LightGBM Production |
| Gold Parquet | 23 features + `event_ts` + cible = **25** colonnes | `GOLD_KEEP_COLUMNS` |
| Anomalie | **16** colonnes `AnomalyFeatures` | Isolation Forest (pas le même schéma) |
| Fenêtre | `operational_start = 2024-05-15` | Filtre **avant** lags / rolling |
| Volume | 17 544 h brutes → **3 383** h outage écartées → **13 993** h Gold | Dont 168 h de warm-up lags |

**Phrase :** « Le Gold a 23 features de prévision. L’Isolation Forest en a 16, plus compactes, avec les **shares** de pôles et le résidu — des choses qu’on **interdit** en prévision pour ne pas fuiter la cible. »

---

## 1. Features — une par une

Ordre du contrat `UM6P_FORECAST_FEATURES`. Construction : `add_temporal_load_features()` **après** `filter_sensor_outages()`. Les lags utilisent `shift(1)` : pas de fuite de \(y_t\) dans \(X_t\).

### 1.1 Cible

**`campus_load_kw`** — kW, charge horaire du jumeau (GU + Science + Engineering).  
**Pourquoi :** c’est ce qu’on prévoit (`POST /predict`) et ce que l’IF lit comme état courant (`POST /anomaly`).  
**Impact :** moyenne opérationnelle ≈ 223 kW ; pics > 300 kW. Sans le filtre janvier–mai (zéros), LightGBM et l’IF apprennent que « normal = 0 kW ».

---

### 1.2 Calendrier cyclique (sin / cos)

On n’envoie **pas** l’heure brute 0–23 : 23 h et 0 h seraient « loin » pour un modèle linéaire. On mappe la période sur un cercle : \(\sin(2\pi x / P)\), \(\cos(2\pi x / P)\).

| Feature | Unité | Construction | Pourquoi le modèle en a besoin | Signe / impact attendu |
|---|---|---|---|---|
| `hour_sin` / `hour_cos` | [−1, 1] | heure / 24 | Cycle journalier (creux nuit, rampe matin, plateau journée) | Forts après les lags. Notebook XGBoost : `hour_sin` 0,024 · `hour_cos` 0,022 — 3ᵉ et 4ᵉ importances |
| `dow_sin` / `dow_cos` | [−1, 1] | jour de semaine / 7 | Semaine universitaire ≠ week-end | `dow_sin` 0,017 (notebook). Distingue lundi–vendredi vs samedi–dimanche sans casser la circularité dimanche→lundi |
| `month_sin` / `month_cos` | [−1, 1] | mois / 12 | Saison (chaud Benguerir → clim) | Plus faible que l’heure : le jumeau a déjà `doy_*` et la météo |
| `doy_sin` / `doy_cos` | [−1, 1] | jour de l’année / 365,25 | Saison plus fine que le mois (équinoxes, rentrée) | Spécifique **Um6pFeatures** (absent d’AshraeFeatures). Complète HDD/CDD |

**Phrase :** « Sin et cos, c’est pour que minuit ne soit pas un saut artificiel. L’heure cyclique est le premier signal **non-lag** : le campus a un profil horaire très marqué. »

---

### 1.3 Indicateurs calendaires

| Feature | Unité | Construction | Pourquoi | Impact |
|---|---|---|---|---|
| `is_weekend` | 0/1 | `dayofweek ≥ 5` | Occupation week-end plus basse | Signe **négatif** attendu sur la charge (moins d’amphis, moins de labos) |
| `is_break` | 0/1 | `academic_term == "break"` | Vacances / rupture pédagogique du calendrier jumeau | Signe **négatif** : baisse d’occupation. L’IF le garde aussi (régime « campus vide » ≠ anomalie) |

**Phrase :** « `is_break`, ce n’est pas un jour férié ASHRAE. C’est le calendrier académique du jumeau. Si je le retire, le modèle prend une vacance pour une panne. »

---

### 1.4 Lags et rolling — le cœur du jumeau

Tous **causaux** : calculés sur la série **déjà filtrée** (pas de zéros janvier–mai dans le lag).

| Feature | Unité | Construction | Pourquoi | Impact |
|---|---|---|---|---|
| `load_lag_1h` | kW | charge à \(t-1\) | Inertie horaire (un campus ne saute pas de 80 kW en une heure hors incident) | **Predicteur n°1.** Pearson \(r \approx 0{,}93\). Gain XGBoost notebook **0,71**. La baseline Production **est** ce lag |
| `load_lag_24h` | kW | charge à \(t-24\) | Même heure la veille (profil journalier) | **n°2.** Pearson \(r \approx 0{,}90\). Gain XGBoost **0,13**. Fort, mais ici **moins** que lag 1 h (le jumeau est très persistant heure à heure) |
| `load_lag_168h` | kW | charge à \(t-168\) | Même heure la semaine précédente | Pearson \(r \approx 0{,}77\). Gain **0,021**. Capture le rythme hebdo (lundi vs dimanche) |
| `rolling_mean_24h` | kW | moyenne des 24 h **précédentes** (`shift(1).rolling(24)`) | Niveau récent du campus (régime haut / bas) | Pearson \(r \approx 0{,}69\). Gain **0,012**. Lisse le bruit sans copier \(y_t\) |
| `rolling_std_24h` | kW | écart-type 24 h passé | Volatilité récente (journée agitée vs plate) | Faible en prévision ; **critique** pour l’IF (z-score) |
| `rolling_mean_168h` | kW | moyenne 168 h passée | Tendance hebdomadaire | Faible gain isolé ; ancre le niveau de saison |

**Piège jury :** « Le lag 24 h domine toujours. »  
**Réponse honnête :** « Sur l’**ancien** modèle ASHRAE (`square_feet`), oui, `lag_24h` était n°1 (gain 0,64). Sur **ce** jumeau campus, le notebook XGBoost et la matrice Pearson disent **`load_lag_1h` d’abord**, puis 24 h. Persistence horaire > cycle quotidien. »

**Piège fuite :** les rolling sont en `shift(1)` : on ne met **pas** l’heure courante dans la moyenne. Sinon WAPE truqué.

---

### 1.5 Météo Benguerir (Open-Meteo, jointure `event_ts`)

| Feature | Unité | Construction | Pourquoi | Impact |
|---|---|---|---|---|
| `temperature_c` | °C | météo réelle Benguerir | HVAC campus (clim surtout) | Pearson **faible** \(r \approx 0{,}08\) en linéaire. LightGBM s’en sert via **non-linéarité** + interactions. Pas un driver linéaire simple |
| `relative_humidity_pct` | % | idem | Confort / enthalpie, clim | Même constat : lien linéaire faible ; utile avec `temp_x_humidity` |
| `wind_speed` | (unité Open-Meteo, typically km/h ou m/s selon CSV) | `merge_benguerir_weather` | Infiltration, ressenti, parfois refroidissement naturel | Feature optionnelle ajoutée si la fusion réussit ; contrat v1 l’inclut. Impact secondaire |

**Phrase :** « La météo seule corrèle peu (0,08). Ce n’est pas que la température ne compte pas : c’est que l’effet passe par **CDD, HDD et les interactions**, et par les arbres, pas par une droite. »

---

### 1.6 Interactions et degrés-jours (base 18 °C)

| Feature | Unité | Construction | Pourquoi | Impact |
|---|---|---|---|---|
| `temp_x_hour` | °C·h | `temperature_c × hour` | Un 35 °C à 15 h ≠ un 35 °C à 3 h (occupation × clim) | Gain XGBoost notebook **0,011** (8ᵉ). Signe : chaleur **en journée** pousse la charge |
| `HDD` | °C | \(\max(18 - T, 0)\) | Degré-heure **chauffage** | T < 18 °C → chauffage (hivers Benguerir, nuits). Hausse de charge attendue si le jumeau a un volet heating. Moins dominant qu’en Europe |
| `CDD` | °C | \(\max(T - 18, 0)\) | Degré-heure **climatisation** | T > 18 °C → **hausse** de charge (clim). Le signal météo le plus lisible pour un jury à Benguerir |
| `temp_x_humidity` | °C (T × HR/100) | interaction confort | Chaud + humide → clim plus dure (enthalpie) | Spécifique Um6p (pas dans AshraeFeatures). Pearson linéaire encore modeste ; les arbres s’en servent pour les **pics d’été** |

**Phrase :** « CDD monte quand il fait plus de 18 °C : je m’attends à **plus** de kW. HDD c’est l’inverse, le froid. `temp_x_humidity`, c’est le combo étouffant. On ne mélange pas ça avec `dew_temperature` ASHRAE. »

---

### 1.7 Features **uniquement** Isolation Forest (hors prévision)

Interdites en forecast : elles **contiennent** \(y_t\) ou une décomposition quasi égale à \(y_t\).

| Feature | Unité | Construction | Pourquoi l’IF en a besoin | Impact |
|---|---|---|---|---|
| `campus_load_kw` | kW | charge **courante** | L’IF juge l’heure actuelle, il ne prévoit pas | Amplitude : un pic 320 kW isolé vs un plateau 223 kW |
| `load_residual_24h` | kW | \(y_t - \) rolling_mean_24h | Écart au régime des 24 h | Gros résidu = candidat anomalie (pic ou creux) |
| `load_zscore_24h` | sans unité | résidu / (std_24h + ε) | Résidu **normalisé** (un +20 kW n’est pas le même événement si σ = 5 ou σ = 30) | Seuil d’étrangeté indépendant du niveau |
| `gu_share` | fraction | `gu_load_kw / campus` | Mix pôle gouvernance (~40 % design) | Déséquilibre de mix **sans** recopier l’amplitude (anti-colinéarité) |
| `science_share` | fraction | idem Science (~35 %) | Labos vs services | IF : mix atypique (ex. Science à 70 % alors que le design est ~35 %) |
| `engineering_share` | fraction | idem Engineering (~25 %) | Ateliers / salles de cours | Même logique. Power BI affiche 37/34/28 % par arrondi visuel — le **contrat** reste les shares Gold |

**Phrase :** « Les kW bruts des pôles, c’est presque la cible trois fois. On les a remplacés par des **parts**. L’IF voit un mix bizarre ; LightGBM ne les voit pas, sinon il tricherait. »

---

### 1.8 Ce qu’on **ne** met pas dans Um6pFeatures

- `square_feet`, `air_temperature`, `dew_temperature`, `cloud_coverage`, `lag_1h` (nom ASHRAE) → **autre schéma**.
- Shares de pôles → fuite.
- `load_residual_24h` / z-score → fuite (utilisent \(y_t\)).
- Heures `campus_load_kw ≤ 1` et tout `event_ts < 2024-05-15`.

---

## 2. Métriques — formules en mots, seuils de CE campus

Toutes calculées dans `eval_reg()` sur le **test temporel 80/20** (queue sept.–déc. 2025, **pas** de shuffle). Prédictions clipées à ≥ 0 kW.

### 2.1 WAPE — la métrique qui décide

**En mots :** somme des erreurs absolues, divisée par la somme des charges observées, × 100.  
Une heure à 250 kW pèse plus qu’une heure à 80 kW. C’est voulu.

**Sur ce campus :** LightGBM **2,066 %**. Gate CI `DEFAULT_WAPE_MAX = 3.0` (`gates.py`). Baseline lag 1 h = **3,185 %** → elle **raterait** la gate. Marge ≈ 1,12 point (~35 % d’erreur en moins vs naïve).

**Piège MAPE :** MAPE divise **heure par heure** par \(y_t\). Une heure à 5 kW avec 2 kW d’erreur = 40 % et explose la moyenne. Après outage on a filtré les zéros, mais il reste des creux. **WAPE** agrège le dénominateur : le jury énergétique lit « 2 % de la charge totale », pas « moyenne de pourcentages instables ».

**Phrase :** « On gate à 3 %. La naïve est à 3,19 %, donc le feature engineering **sert** : sans Gold, on ne passe pas. LightGBM à 2,07 % n’est pas un WAPE de compteurs live. »

### 2.2 RMSE — 6,529 kW

**En mots :** racine de la moyenne des carrés d’erreur. Punie les **gros** écarts (un pic raté de 40 kW coûte plus que dix écarts de 4 kW).

**Lecture campus :** ~6,5 kW d’erreur RMS sur une charge ~223 kW. Complément du WAPE, **ne décide pas** la promotion seul.

### 2.3 MAE — 4,848 kW

**En mots :** moyenne des |erreur|, même poids pour chaque heure. Plus « médian » que le RMSE. Écart RMSE−MAE (6,53 vs 4,85) = présence de queues (pics).

### 2.4 R² — 0,9603

**En mots :** part de variance de la charge expliquée vs prédire la moyenne. 0,96 = le modèle suit le profil, pas seulement le niveau moyen. Baseline lag 1 h déjà à 0,89 : la série est autocorrélée ; le gain LightGBM est le **reste** (calendrier + météo + non-linéarité).

### 2.5 Contrôle train / test (`um6p_train_test_fit.csv`)

LightGBM : WAPE train 1,443 % / test 2,066 % / gap 0,623 → verdict script **BON FIT** (gap < 1,5 et test < 5 %). ExtraTrees gap 1,113 : un peu plus collé au train, WAPE test quasi identique — on garde LightGBM pour le packaging Docker (~2 ms).

### 2.6 Isolation Forest — pas de F1

| Métrique IF | Valeur | Utilité |
|---|---|---|
| `contamination` | ~1 % (dynamique `suggest_contamination`) | Budget d’alertes : viser ~1 % des heures |
| `n_anomalies` | **140** / 13 993 | Volume de triage, pas une vérité terrain |
| `anomaly_rate` | ≈ 1,00 % | Cohérent avec la contamination — **ce n’est pas une preuve de qualité** |
| `mean_load_normal` | ≈ 223 kW | Après filtre : les « normaux » sont opérationnels |
| `mean_load_anomaly` | ≈ 229,5 kW | Avant filtre c’était **6,2 kW** (les zéros). Preuve que le filtre a changé **ce** que l’IF signale |
| F1 / précision / rappel | **absents** | Pas de labels d’anomalies métier. Dire « unsupervised, triage » |

**Phrase :** « Je n’ai pas de matrice de confusion. L’IF n’a pas d’étiquettes. Les 140 points sont un **triage** à 1 %, pas une F1. Si je vous invente une précision, je mens. »

### 2.7 PSI — moniteur, pas note du modèle

**En mots :** on découpe chaque feature (déciles d’**entraînement**) ; on compare la part actuelle \(q\) à la part attendue \(p\) : somme \((q-p)\ln(q/p)\).

Features monitorées (`build_drift_baseline.py`) : `temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h`. Fenêtre serving : 500 points, min 50.

**Seuils** (`drift.py` / `GET /drift`) : < 0,10 stable · 0,10–0,25 modéré · **> 0,25 significatif**.

**Démo replay :** PSI max ≈ **6,97** = **significatif**.  
**Piège :** « Votre modèle a dérivé, il est faux. »  
**Réponse :** « Le replay IoT n’a pas la même distribution que le Gold d’entraînement. Un PSI élevé ici, c’est le **moniteur qui marche**, pas un WAPE cassé. Avant des meters réels, on re-baseline. »

**Pas de SHAP** versionné sur le LightGBM Production. L’importance dispo est (1) Pearson Gold, (2) gain **XGBoost** du notebook (jeu un peu plus maigre, avant `doy_*` / HDD / CDD / `wind_speed` / `temp_x_humidity`). Ne pas citer le CSV `platform/eda/feature_importance.csv` : c’est le **legacy ASHRAE** (`square_feet`).

---

## 3. Modèles — les 8 + Isolation Forest + CatBoost

Même Gold, même split temporel, expérience MLflow `UM6P-Campus-Energy`. Zoo : `train_um6p_forecast.py` `_model_zoo()`.

### 3.1 Tableau champion (test)

| Rang | Modèle | Famille | WAPE % | RMSE kW | MAE kW | R² | Verdict dépôt |
|---|---|---|---|---|---|---|---|
| 1 | **LightGBM** | Boosting histogrammes | **2,066** | **6,529** | **4,848** | **0,9603** | **Production** `um6p-lightgbm-campus` |
| 2 | ExtraTrees | Forêt (splits aléatoires) | 2,077 | 6,624 | 4,875 | 0,9591 | Évalué, non servi |
| 3 | HistGBM | Boosting sklearn | 2,077 | 6,555 | 4,875 | 0,9600 | Évalué, artefact pkl |
| 4 | XGBoost | Boosting | 2,130 | 6,754 | 4,999 | 0,9575 | Longtemps candidat ; pas le défaut Docker |
| 5 | RandomForest | Bagging | 2,206 | 7,153 | 5,178 | 0,9523 | Évalué |
| 6 | Ridge | Linéaire L2 + scaler | 2,629 | 8,096 | 6,171 | 0,9390 | Baseline savante |
| 7 | ElasticNet | Linéaire L1+L2 + scaler | 2,668 | 8,264 | 6,262 | 0,9364 | Évalué |
| 8 | Baseline (`load_lag_1h`) | Naïf | 3,185 | 10,653 | 7,475 | 0,8943 | Plancher ; **au-dessus** de la gate 3 % |

Gain LightGBM vs naïve : ≈ −1,12 pt WAPE, RMSE −39 %. Inférence LightGBM ≈ 2 ms (ch. 3).

### 3.2 Comment chacun prédit (1–2 phrases, ce dépôt)

**Baseline (`load_lag_1h`).**  
Copie la charge d’il y a une heure. Zéro apprentissage. Sert à prouver que le Gold **ajoute** quelque chose : 3,185 % > gate 3 %.

**Ridge.**  
Droite après `StandardScaler` : \(\hat y = w^\top x\), pénalité L2 (`alpha=1`). Capture l’essentiel des lags (d’où 2,63 %, déjà sous 3 %) mais **rate** clim × heure × break. Montre que le problème n’est pas 100 % linéaire.

**ElasticNet.**  
Comme Ridge, plus un peu de L1 (`l1_ratio=0.3`) qui peut mettre des poids à zéro. Ici **légèrement pire** que Ridge (2,668 vs 2,629) : on n’avait pas besoin d’un sparse brutal, les 23 colonnes servent.

**RandomForest.**  
Moyenne de 250 arbres (`max_depth=14`). Chaque arbre partitionne lags / calendrier / météo. Robuste, plus lent (~8 ms), un peu moins précis que le boosting (2,21 %).

**ExtraTrees.**  
Comme une forêt, mais seuils de split **tirés au hasard** (moins de variance, souvent plus de biais). Ici **quasi champion** (2,077 %). Non retenu : artefact LightGBM déjà dans l’image, latence, écosystème MLflow du PFE.

**HistGBM** (`HistGradientBoostingRegressor`).  
Boosting sklearn par histogrammes (cousin conceptuel de LightGBM). `max_iter=350`, `max_depth=6`. WAPE 2,077 %, R² 0,960. Gardé comme témoin « sklearn pur » ; pas le pkl Docker par défaut.

**XGBoost.**  
Boosting régularisé (`n_estimators=400`, `max_depth=6`, `lr=0.05`). Fit avec `eval_set` test. WAPE 2,13 %. Très bon ; cédé à LightGBM pour le WAPE et le bundle `um6p_lightgbm_campus.pkl`. Les importances du **notebook** viennent de lui (jeu à 17 colonnes, avant contrat 23).

**LightGBM (Production).**  
Boosting par histogrammes, croissance leaf-wise (`n_estimators=400`, `max_depth=6`, `lr=0.05`, `subsample=0.85`). Enchaîne des arbres qui corrigent l’erreur du précédent. C’est lui qui capte CDD × occupation sans qu’on écrive la formule. Servi `MODEL_KIND=um6p`, registre `um6p-lightgbm-campus`.

**CatBoost.**  
**Pas dans les 8.** Comparé **conceptuellement** au ch. 2 (catégorielles natives). Non entraîné : LightGBM / XGBoost / HistGBM couvrent déjà le boosting, packaging MLOps plus direct (`chapitre3.tex`). Si le jury dit « pourquoi pas CatBoost ? » : « Évalué dans l’état de l’art, **pas** dans ` _model_zoo()`. »

**Isolation Forest.**  
`RobustScaler` → 300 arbres d’isolation. Une observation « facile à isoler » (peu de coupes) = score atypique. Contamination ~1 % → ~140 flags. Export ONNX `um6p_if_campus.onnx`. Pas un classifieur supervisé.

**Pôles (hors les 8).**  
XGBoost séparés `gu_load_kw` / `science` / `engineering` si colonnes présentes (pas dans le Gold contrat). Option `--skip-poles` / Gold sans pôles.

### 3.3 Pourquoi LightGBM et pas ExtraTrees ?

« ExtraTrees est à 2,077 %, LightGBM à 2,066 % — l’écart est petit. On retient LightGBM parce que c’est le **meilleur WAPE**, l’artefact déjà **baké** dans Docker, et ~2 ms. Ce n’est pas un écart scientifique énorme ; c’est un choix **MLOps**. »

---

## 4. « La matrice » — ce qui existe vraiment

Il n’y a **pas** une seule matrice. Trois objets dans le mémoire / le code ; un quatrième que le jury attend souvent **n’existe pas**.

### 4.1 Matrice de corrélation Pearson (celle du mémoire)

**Où :** `chapitre3.tex` fig. `correlation_matrix_gold.png`, générée par `latex_report/scripts/generate_correlation_matrix.py` sur le Gold (13 993 h).

**Comment la lire (un paragraphe) :**  
Chaque case est \(r\) entre −1 et 1. La **première ligne / colonne utile**, c’est `campus_load_kw`. Les lags sont **rouges foncés** (0,93 / 0,90 / 0,77) : le campus d’à l’heure d’avant ressemble à maintenant — d’où la baseline forte. Température et humidité sont **pâles** (~0,08) : pas de droite météo→kW. `is_weekend` / `is_break` ne sont pas colinéaires avec la cible au point d’exploser Ridge. Les shares de pôles ne sont **pas** dans cette heatmap forecast : elles sont réservées à l’IF. Si deux lags sont très corrélés entre eux, ce n’est pas un bug : LightGBM s’en arrange ; Ridge le sent (d’où l’écart 2,63 vs 2,07).

### 4.2 Tableau d’importance (notebook XGBoost, pas SHAP)

Top 8 (jeu notebook, 17 features) : `load_lag_1h` 0,71 · `load_lag_24h` 0,13 · `hour_sin` 0,024 · `hour_cos` 0,023 · `load_lag_168h` 0,021 · `dow_sin` 0,017 · `rolling_mean_24h` 0,012 · `temp_x_hour` 0,011.

**Lecture :** le gain mesure à quel point un split sur cette colonne **réduit l’erreur**. Ici 84 % du gain est dans **deux lags**. Le calendrier et `temp_x_hour` jouent en **complément** (le 1,12 point WAPE au-dessus de la naïve). Ce n’est **pas** l’importance LightGBM Production 23 colonnes ; c’est le diagnostic du notebook. Pas de SHAP dans le repo UM6P.

### 4.3 Tableau de comparaison des 8 modèles

`um6p_model_comparison.csv` + `tab:huit-modeles` (ch. 4). **C’est une matrice de ranking**, pas une corrélation. Lire **en colonnes** : WAPE pour la gate, RMSE pour les pics, R² pour le suivi de forme. La ligne 8 au-dessus de 3 % justifie tout le Gold.

### 4.4 Matrice de confusion — **n’existe pas**

Aucune `confusion matrix` dans le code, le mémoire ou les notebooks UM6P. L’Isolation Forest est **non supervisé** : pas de y « anomalie métier ». Inventer TP/FP serait une faute. On montre les **140** scores, le before/after outage (6,2 kW → 229,5 kW), et on s’arrête.

---

## 5. Enchaînement oral 90 secondes (si on te dit « explique tes features »)

1. « 23 features Um6p, pas Ashrae. Gold après 15 mai 2024, 13 993 heures. »  
2. « Les lags dominent : lag 1 h à r 0,93, c’est l’inertie. Lag 24 h le profil journalier. Sans ça, WAPE 3,19 %, gate ratée. »  
3. « Calendrier en sin/cos + `is_break` pour les vacances. Météo Benguerir via CDD / interaction, pas via une corrélation linéaire (r 0,08). »  
4. « LightGBM 2,07 % WAPE, RMSE 6,53 kW, R² 0,96. ExtraTrees est collé ; on sert LightGBM. CatBoost n’est pas dans les 8. »  
5. « IF 140 points, 1 %, pas de F1. Matrice du mémoire = Pearson Gold. Pas de confusion matrix. »  
6. « PSI 6,97 en replay = moniteur, pas échec du WAPE. Jumeau, pas meters. »

---

## 6. Anti-pièges (une ligne chacun)

| Piège | Réponse |
|---|---|
| Compteurs live UM6P | Confidentialité → jumeau ASHRAE + météo Benguerir |
| MAPE 2 % | On reporte **WAPE** ; MAPE explose sur creux |
| F1 de l’IF | Pas de labels → pas de F1 |
| CatBoost meilleur | Pas entraîné ; boosting déjà couvert |
| Mélanger `/predict` ASHRAE | `square_feet` vs `doy_*` / `temp_x_humidity` → contrat cassé |
| PSI élevé = modèle mort | Replay ≠ baseline train ; seuils 0,10 / 0,25 |
| Importance `square_feet` | Fichier EDA **legacy**, pas le campus |
| Lag 24 h toujours n°1 | Vrai ASHRAE historique ; **ici** lag 1 h n°1 |
| Shares en prévision | Fuite (somme des pôles ≈ campus) |
)

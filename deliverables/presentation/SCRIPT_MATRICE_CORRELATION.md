# Script oral — Matrice de corrélation (60–90 s)

**CAMPUS Ω** · Achraf ER-RAHOUTI · jury PFE  
**Usage :** pointer la figure pendant que tu parles. Ne pas lire les cases une par une.

---

## Source de vérité (dépôt)

| Élément | Valeur |
|---|---|
| **Figure mémoire** | **Figure 3.6** (`fig:correlation-matrix-ch3`, p. 42) |
| **Fichier image** | `latex_report/figures/ch2_ch3/correlation_matrix_gold.png` |
| **Génération** | `latex_report/scripts/generate_correlation_matrix.py` |
| **Données** | Gold `um6p_gold_features.parquet` — **13 993 h** post-filtre (`operational_start = 2024-05-15`) |
| **Méthode** | Corrélation de **Pearson** \(r \in [-1, 1]\) sur 15 features (sous-ensemble lisible du contrat Um6pFeatures) |

### Variables dans la heatmap (15 colonnes)

`campus_load_kw`, `load_lag_1h`, `load_lag_24h`, `load_lag_168h`, `rolling_mean_24h`, `temperature_c`, `relative_humidity_pct`, `temp_x_humidity`, `HDD`, `CDD`, `hour_sin`, `hour_cos`, `doy_sin`, `is_weekend`, `is_break`

*(Les shares de pôles ne sont pas dans cette matrice forecast — réservées à l’Isolation Forest.)*

### Corrélations clés avec `campus_load_kw` (Pearson exact, Gold)

| Variable | \(r\) |
|---|---|
| `load_lag_1h` | **0,934** |
| `load_lag_24h` | **0,897** |
| `load_lag_168h` | **0,765** |
| `rolling_mean_24h` | **0,689** |
| `temperature_c` | 0,082 |
| `relative_humidity_pct` | 0,066 |

### Multicolinearité entre lags (normal, attendu)

| Paire | \(r\) |
|---|---|
| lag 1h ↔ lag 24h | 0,850 |
| lag 1h ↔ lag 168h | 0,721 |
| lag 24h ↔ lag 168h | 0,752 |

### Autres matrices dans le projet (ne pas confondre)

- **Notebook EDA** : `assets/figures/um6p_notebook/04_correlations_zeros.png` — diagnostic poles / zeros (pas celle du mémoire).
- **Matrice de confusion** : **n’existe pas** (IF non supervisé, pas de labels anomalie).

---

## Script oral (~75 s)

> *(Ouvre la Figure 3.6 du chapitre 3, ou la slide EDA si tu l’as.)*

« Cette figure, c’est une **matrice de corrélation de Pearson** calculée sur la couche **Gold** : 13 993 heures après le filtre d’outage du 15 mai 2024. Chaque case, c’est un coefficient \(r\) entre −1 et 1 : à quel point deux variables **varient ensemble en linéaire**. *(ma tchafchaf f la ligne dial `campus_load_kw` — c’est là l’essentiel.)*

Je pointe la **ligne de la cible** `campus_load_kw`. On voit tout de suite les **lags de charge** en rouge foncé : **0,93** pour `load_lag_1h`, **0,90** pour 24 h, **0,77** pour 168 h, et **0,69** pour la moyenne glissante 24 h. Ça prouve l’**autocorrélation** du campus : la charge d’à l’heure d’avant ressemble fortement à maintenant — d’où notre baseline naïve à 3,2 % de WAPE. LightGBM exploite ces lags **plus** le calendrier et la météo pour descendre à **2,07 %**.

À l’inverse, température et humidité sont **pâles** — \(r \approx 0,08\) : pas de relation linéaire simple météo → kW. La météo passe par les **interactions**, HDD/CDD et le **non-linéaire** des arbres.

**Ce que ça ne dit pas :** ce n’est **pas** une matrice de confusion — l’IF n’a pas de vrais/faux positifs labellisés. Et Pearson ne prouve **pas** la causalité : corrélation ≠ cause.

**Piège jury :** « Vos lags sont très corrélés entre eux — problème de multicolinéarité ? »  
**Réponse :** « Oui, les lags se ressemblent — c’est normal sur une série temporelle. Pour **Ridge**, ça pénalise — d’où 2,63 % vs 2,07 % pour LightGBM. Les **tree models** choisissent le split le plus utile ; la colinéarité entre lags n’empêche pas le champion. »

---

## Gestes à l’écran (3 secondes chacun)

1. **Coin haut-gauche** → `campus_load_kw` × `load_lag_1h` (**0,93**).
2. **Bande rouge** le long de la ligne cible → les trois lags + rolling.
3. **Cases pâles** → `temperature_c`, `relative_humidity_pct` (~0,08).
4. **Ne pas montrer** une confusion matrix — elle n’existe pas dans le projet.

---

## Phrase de secours (15 s)

« Matrice Pearson Gold, Figure 3.6 : les lags justifient le feature engineering ; la météo est faible en linéaire mais utile en non-linéaire ; ce n’est ni une confusion matrix ni une preuve de causalité. »

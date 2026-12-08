# Etude economique — Campus UM6P Benguerir (MAD)

**Genere :** 2026-07-18T15:05:40Z  
**Source :** jumeau numerique (`um6p_hourly_timeline.csv`, 17,544 h)

> Estimation basee sur le jumeau ASHRAE + meteo Benguerir. Non substitut a un audit ONEE / compteurs reels.

## Hypotheses

| Parametre | Valeur |
|-----------|--------|
| Tarif reference | 1.1 MAD/kWh |
| Cible optimisation | 8.0 % (regles Gold / HVAC) |
| Salles modelees | 22 (GU + Science + Engineering) |

## Budget energie estime

| Periode | kWh | Cout (MAD) |
|---------|-----|------------|
| Annuel (extrapole) | 1,930,244 | 2,123,268 |
| Mensuel (moy. 7j) | 125,086 | 137,595 |
| Journalier (moy. 7j) | — | 4,586.51 |

## Economies potentielles (scenario 8.0 %)

| Periode | Economie (MAD) |
|---------|----------------|
| Mensuelle | 11,008 |
| Annuelle | 169,861 |

## Gate detecteur d'anomalies

| Metrique | Valeur | Seuil staging | Seuil production |
|----------|--------|---------------|------------------|
| F1 | 38.1% | 35% | 75% |
| Statut | **staging ONNX export** | | |

## Integration memoire

Copier le snippet LaTeX : `deliverables/reports/economic_study_mad_snippet.tex`

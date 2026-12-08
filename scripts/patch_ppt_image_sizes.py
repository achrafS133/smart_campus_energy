#!/usr/bin/env python3
"""Patch presentation build script for jury-readable figure sizes."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ROOT / "deliverables" / "presentation" / "build_presentation_soutenance_final.py",
    ROOT / "deliverables" / "presentation" / "build_presentation_um6p_v2.py",
]

LAYOUT_BLOCK = '''
# Jury-readable image layout presets (13.333" x 7.5" slide)
IMG_FULL = dict(bl=0.35, bt=1.20, bw=12.60, bh=5.90)   # ~89% slide area
IMG_HERO = dict(bl=0.35, bt=1.25, bw=12.60, bh=5.75)   # hero screenshots
IMG_TWO_L = dict(bl=0.35, bt=1.35, bw=6.05, bh=5.35)   # two-up left (~45%)
IMG_TWO_R = dict(bl=6.93, bt=1.35, bw=6.05, bh=5.35)   # two-up right
IMG_CAP_Y = 6.78
'''

FIT_IMAGE_NEW = '''def fit_image(s, path, bl, bt, bw, bh, *, cover=False, min_width=None):
    """Place image in box (inches). Default: contain + center. cover=True: fill box (crop)."""
    path = str(path)
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Image : {os.path.basename(path)}]", size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    _track(path)
    iw, ih = Image.open(path).size
    r = iw / ih
    box_r = bw / bh
    if cover:
        if box_r > r:
            w, h = bw, bw / r
        else:
            h, w = bh, bh * r
    else:
        if box_r > r:
            h, w = bh, bh * r
        else:
            w, h = bw, bw / r
    if min_width is not None and w < min_width:
        w = min_width
        h = w / r
        if h > bh:
            h = bh
            w = h * r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def fit_full(s, path):
    fit_image(s, path, **IMG_FULL)


def fit_hero(s, path):
    fit_image(s, path, **IMG_HERO, cover=True)


def fit_two(s, path, side="left"):
    fit_image(s, path, **(IMG_TWO_L if side == "left" else IMG_TWO_R))


def cap_full(s, text):
    caption(s, IMG_FULL["bl"], IMG_CAP_Y, IMG_FULL["bw"], text)


def cap_hero(s, text):
    caption(s, IMG_HERO["bl"], IMG_CAP_Y, IMG_HERO["bw"], text)


def cap_two(s, text, side="left"):
    box = IMG_TWO_L if side == "left" else IMG_TWO_R
    caption(s, box["bl"], IMG_CAP_Y, box["bw"], text)'''

OLD_FIT = '''def fit_image(s, path, bl, bt, bw, bh):
    path = str(path)
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Image : {os.path.basename(path)}]", size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    _track(path)
    iw, ih = Image.open(path).size
    r = iw / ih
    if bw / bh > r:
        h, w = bh, bh * r
    else:
        w, h = bw, bw / r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))'''

# Slide content replacements (old block -> new block)
SLIDE_PATCHES: list[tuple[str, str]] = [
    # Objectifs — larger chart two-up left
    (
        '''    s = content(prs, 0, "Objectifs & contributions")
    fit_image(s, FIGS / "chart_objectives_kpi.png", 0.55, 1.55, 6.2, 4.55)
    caption(s, 0.55, 6.12, 6.2, "Objectifs mesurables — MAPE/WAPE, latence, couverture salles.")
    bullet_card(s, 7.0, 1.55, 5.75, 4.7, "Contributions", [''',
        '''    s = content(prs, 0, "Objectifs & contributions")
    fit_two(s, FIGS / "chart_objectives_kpi.png", "left")
    cap_two(s, "Objectifs mesurables — MAPE/WAPE, latence, couverture salles.", "left")
    bullet_card(s, 7.0, 1.55, 5.75, 4.85, "Contributions", [''',
    ),
    # Dataset — split figure to dedicated full-bleed slide
    (
        '''    s = content(prs, 1, "Dataset jumeau UM6P 2024–2025")
    bullet_card(s, 0.6, 1.55, 5.5, 4.85, "Caractéristiques", [
        "22 salles · 3 bâtiments · période 2024–2025.",
        "17 544 h RAW → ~14 k h opérationnelles post-filtre.",
        "385 968 relevés · charge campus + pôles GU / Science / Engineering.",
        "Météo Benguerir réelle · calendrier cyclique campus.",
        "Export : um6p_hourly_timeline.csv + um6p_digital_twin.json.",
    ])
    fit_image(s, nb_fig("01_distributions.png"), 6.35, 1.55, 6.4, 4.55)
    caption(s, 6.35, 6.15, 6.4, "Fig. EDA — distributions charge & calendrier (notebook §3.1).")

    s = content(prs, 1, "EDA — profils temporels")
    fit_image(s, nb_fig("02_profils_temporels.png"), 0.55, 1.45, 12.2, 5.15)
    caption(s, 0.55, 6.62, 12.2, "Fig. EDA — profils horaires / hebdomadaires & série globale (notebook §3.2).")

    s = content(prs, 1, "EDA — pôles campus & météo Benguerir")
    fit_image(s, nb_fig("03_poles_meteo.png"), 0.55, 1.45, 12.2, 5.15)
    caption(s, 0.55, 6.62, 12.2, "Fig. EDA — contribution pôles + variables météo (notebook §3.3).")

    s = content(prs, 1, "EDA — corrélations & zéros RAW")
    fit_image(s, nb_fig("04_correlations_zeros.png"), 0.55, 1.45, 12.2, 5.15)
    caption(s, 0.55, 6.62, 12.2, "Fig. EDA — corrélations + diagnostic heures à 0 kW (notebook §3.4).")''',
        '''    s = content(prs, 1, "Dataset jumeau UM6P 2024–2025")
    bullet_card(s, 0.55, 1.55, 12.2, 4.85, "Caractéristiques", [
        "22 salles · 3 bâtiments · période 2024–2025.",
        "17 544 h RAW → ~14 k h opérationnelles post-filtre.",
        "385 968 relevés · charge campus + pôles GU / Science / Engineering.",
        "Météo Benguerir réelle · calendrier cyclique campus.",
        "Export : um6p_hourly_timeline.csv + um6p_digital_twin.json.",
    ])

    s = content(prs, 1, "EDA — distributions charge & calendrier")
    fit_full(s, nb_fig("01_distributions.png"))
    cap_full(s, "Fig. EDA — distributions charge & calendrier (notebook §3.1).")

    s = content(prs, 1, "EDA — profils temporels")
    fit_full(s, nb_fig("02_profils_temporels.png"))
    cap_full(s, "Fig. EDA — profils horaires / hebdomadaires & série globale (notebook §3.2).")

    s = content(prs, 1, "EDA — pôles campus & météo Benguerir")
    fit_full(s, nb_fig("03_poles_meteo.png"))
    cap_full(s, "Fig. EDA — contribution pôles + variables météo (notebook §3.3).")

    s = content(prs, 1, "EDA — corrélations & zéros RAW")
    fit_full(s, nb_fig("04_correlations_zeros.png"))
    cap_full(s, "Fig. EDA — corrélations + diagnostic heures à 0 kW (notebook §3.4).")''',
    ),
    # Outage — split chart to full slide
    (
        '''    s = content(prs, 1, "Qualité data — outage Jan–Mai 2024")
    bullet_card(s, 0.55, 1.55, 6.2, 3.5, "Diagnostic", [
        "~3 172 h à 0 kW (~18 % RAW) — mois 1–4 >90 % nulles.",
        "Cause : outage / mapping jumeau — pas anomalie métier.",
        "IF sans filtre apprenait « normal = 0 kW » → faux positifs.",
    ])
    bullet_card(s, 7.0, 1.55, 5.75, 3.5, "Early filter", [
        "operational_start = 2024-05-15.",
        "campus_load_kw > 1 kW avant lags / scaler.",
        "dropped_outage_rows = 3 383 (loggé MLflow).",
    ])
    fit_image(s, nb_fig("05_outage_monthly.png"), 0.55, 5.2, 12.2, 1.35)
    caption(s, 0.55, 6.58, 12.2, "Fig. Outage — profil mensuel flatline Jan–Mai (notebook §4).")''',
        '''    s = content(prs, 1, "Qualité data — outage Jan–Mai 2024")
    bullet_card(s, 0.55, 1.55, 6.2, 4.85, "Diagnostic", [
        "~3 172 h à 0 kW (~18 % RAW) — mois 1–4 >90 % nulles.",
        "Cause : outage / mapping jumeau — pas anomalie métier.",
        "IF sans filtre apprenait « normal = 0 kW » → faux positifs.",
    ])
    bullet_card(s, 7.0, 1.55, 5.75, 4.85, "Early filter", [
        "operational_start = 2024-05-15.",
        "campus_load_kw > 1 kW avant lags / scaler.",
        "dropped_outage_rows = 3 383 (loggé MLflow).",
    ])

    s = content(prs, 1, "Outage — profil mensuel flatline Jan–Mai")
    fit_full(s, nb_fig("05_outage_monthly.png"))
    cap_full(s, "Fig. Outage — profil mensuel flatline Jan–Mai (notebook §4).")''',
    ),
    # IF before/after — split table and large two-up figures
    (
        '''    s = content(prs, 1, "Isolation Forest — BEFORE / AFTER filtre")
    simple_table(
        s, 1.4, 1.55,
        ["Métrique", "BEFORE", "AFTER"],
        [
            ("Lignes train", "17 376", "13 993"),
            ("Mean charge anomalie", "6,2 kW", "229,5 kW"),
            ("Anomalies ≤ 1 kW", "8 %", "0 %"),
            ("dropped_outage_rows", "0", "3 383"),
        ],
        [4.2, 3.0, 3.0], row_h=0.5,
    )
    fit_image(s, nb_fig("06_if_before.png"), 0.45, 4.0, 6.2, 2.55)
    fit_image(s, nb_fig("07_if_after.png"), 6.85, 4.0, 6.0, 2.55)
    caption(s, 0.45, 6.58, 12.2, "Fig. IF — anomalies biaisées (gauche) vs charge réelle (droite) · checklist ALL PASS.")''',
        '''    s = content(prs, 1, "Isolation Forest — BEFORE / AFTER filtre")
    simple_table(
        s, 1.4, 1.55,
        ["Métrique", "BEFORE", "AFTER"],
        [
            ("Lignes train", "17 376", "13 993"),
            ("Mean charge anomalie", "6,2 kW", "229,5 kW"),
            ("Anomalies ≤ 1 kW", "8 %", "0 %"),
            ("dropped_outage_rows", "0", "3 383"),
        ],
        [4.2, 3.0, 3.0], row_h=0.55,
    )

    s = content(prs, 1, "IF — visualisation BEFORE / AFTER")
    fit_two(s, nb_fig("06_if_before.png"), "left")
    cap_two(s, "BEFORE — anomalies biaisées (flatline)", "left")
    fit_two(s, nb_fig("07_if_after.png"), "right")
    cap_two(s, "AFTER — charge réelle · checklist ALL PASS", "right")''',
    ),
    # Feature engineering — split to full figure slide
    (
        '''    s = content(prs, 1, "Feature engineering & split temporel")
    bullet_card(s, 0.55, 1.55, 5.5, 4.85, "23 features Um6pFeatures", [
        "Lags : load_lag_1h / 24h / 168h + rolling 24h/168h.",
        "Calendrier cyclique : hour/dow/month/doy sin-cos.",
        "Météo Benguerir : température, humidité, vent, HDD/CDD.",
        "Pôles en shares (anti-fuite) · split temporel 80/20 strict.",
    ])
    fit_image(s, nb_fig("08_split_temporel.png"), 6.3, 1.55, 6.5, 4.85)
    caption(s, 6.3, 6.45, 6.5, "Fig. Split train/test — pas de shuffle (notebook §5.1).")''',
        '''    s = content(prs, 1, "Feature engineering & split temporel")
    bullet_card(s, 0.55, 1.55, 12.2, 2.35, "23 features Um6pFeatures", [
        "Lags : load_lag_1h / 24h / 168h + rolling 24h/168h.",
        "Calendrier cyclique : hour/dow/month/doy sin-cos.",
        "Météo Benguerir : température, humidité, vent, HDD/CDD.",
        "Pôles en shares (anti-fuite) · split temporel 80/20 strict.",
    ])
    fit_full(s, nb_fig("08_split_temporel.png"))
    cap_full(s, "Fig. Split train/test — pas de shuffle (notebook §5.1).")''',
    ),
    # Model comparison — split table and full chart
    (
        '''    s = content(prs, 1, "Comparaison des 8 modèles — champion LightGBM")
    simple_table(
        s, 0.55, 1.5,
        ["Modèle", "WAPE", "RMSE", "R²"],
        [
            ("LightGBM (champion)", "2,07 %", "6,53", "0,960"),
            ("ExtraTrees", "2,08 %", "6,62", "0,959"),
            ("HistGBM", "2,08 %", "6,56", "0,960"),
            ("XGBoost", "2,13 %", "6,75", "0,958"),
            ("RandomForest", "2,21 %", "7,15", "0,952"),
            ("Ridge", "2,63 %", "8,10", "0,939"),
            ("ElasticNet", "2,67 %", "8,26", "0,936"),
            ("Baseline lag-1h", "3,19 %", "10,65", "0,894"),
        ],
        [3.2, 1.6, 1.6, 1.6], row_h=0.38,
    )
    fit_image(s, nb_fig("11_model_comparison.png"), 7.0, 1.5, 5.8, 4.85)
    caption(s, 7.0, 6.38, 5.8, "Fig. Classement WAPE — 8 modèles (notebook §5.3).")''',
        '''    s = content(prs, 1, "Comparaison des 8 modèles — champion LightGBM")
    simple_table(
        s, 0.55, 1.5,
        ["Modèle", "WAPE", "RMSE", "R²"],
        [
            ("LightGBM (champion)", "2,07 %", "6,53", "0,960"),
            ("ExtraTrees", "2,08 %", "6,62", "0,959"),
            ("HistGBM", "2,08 %", "6,56", "0,960"),
            ("XGBoost", "2,13 %", "6,75", "0,958"),
            ("RandomForest", "2,21 %", "7,15", "0,952"),
            ("Ridge", "2,63 %", "8,10", "0,939"),
            ("ElasticNet", "2,67 %", "8,26", "0,936"),
            ("Baseline lag-1h", "3,19 %", "10,65", "0,894"),
        ],
        [3.2, 1.6, 1.6, 1.6], row_h=0.42,
    )

    s = content(prs, 1, "Classement WAPE — 8 modèles")
    fit_full(s, nb_fig("11_model_comparison.png"))
    cap_full(s, "Fig. Classement WAPE — 8 modèles (notebook §5.3).")''',
    ),
    # Overfit — larger two-up
    (
        '''    s = content(prs, 1, "Généralisation — Train vs Test (anti overfit)")
    fit_image(s, nb_fig("09_overfit_bars.png"), 0.45, 1.45, 6.4, 5.15)
    caption(s, 0.45, 6.62, 6.4, "Fig. WAPE / RMSE Train vs Test (notebook §5.3b).")
    fit_image(s, nb_fig("10_overfit_scatter.png"), 7.0, 1.65, 5.9, 4.6)
    caption(s, 7.0, 6.35, 5.9, "Fig. Prédiction vs réel — jeu de test.")''',
        '''    s = content(prs, 1, "Généralisation — Train vs Test (anti overfit)")
    fit_two(s, nb_fig("09_overfit_bars.png"), "left")
    cap_two(s, "Fig. WAPE / RMSE Train vs Test (notebook §5.3b).", "left")
    fit_two(s, nb_fig("10_overfit_scatter.png"), "right")
    cap_two(s, "Fig. Prédiction vs réel — jeu de test.", "right")''',
    ),
    # LightGBM diagnostic — larger two-up
    (
        '''    s = content(prs, 1, "LightGBM — diagnostic & feature importance")
    fit_image(s, nb_fig("12_xgb_diagnostic.png"), 0.55, 1.45, 6.1, 5.15)
    caption(s, 0.55, 6.62, 6.1, "Fig. Série prédite · résidus · importance (notebook §5.4).")
    fit_image(s, FIGS / "chart_feature_importance.png", 6.85, 1.45, 6.0, 5.15)
    caption(s, 6.85, 6.62, 6.0, "Fig. Top features — lags, météo, calendrier cyclique.")''',
        '''    s = content(prs, 1, "LightGBM — diagnostic & feature importance")
    fit_two(s, nb_fig("12_xgb_diagnostic.png"), "left")
    cap_two(s, "Fig. Série prédite · résidus · importance (notebook §5.4).", "left")
    fit_two(s, FIGS / "chart_feature_importance.png", "right")
    cap_two(s, "Fig. Top features — lags, météo, calendrier cyclique.", "right")''',
    ),
    # IF 13 — split to full figure
    (
        '''    s = content(prs, 1, "Isolation Forest — anomalies opérationnelles")
    bullet_card(s, 0.55, 1.55, 5.4, 4.85, "Résultats MLOps", [
        "~140 anomalies (~1 % contamination).",
        "Mean charge anomalie ~230 kW post-filtre.",
        "Artefacts : um6p_if_campus.pkl + ONNX edge.",
        "Registre MLflow : um6p-anomaly-if → Production.",
        "Limite : unsupervised — pas de F1 terrain.",
    ])
    fit_image(s, nb_fig("13_isolation_forest.png"), 6.2, 1.55, 6.6, 4.85)
    caption(s, 6.2, 6.45, 6.6, "Fig. IF — flags anomalies sur charge campus (notebook §6).")''',
        '''    s = content(prs, 1, "Isolation Forest — anomalies opérationnelles")
    bullet_card(s, 0.55, 1.55, 12.2, 2.35, "Résultats MLOps", [
        "~140 anomalies (~1 % contamination).",
        "Mean charge anomalie ~230 kW post-filtre.",
        "Artefacts : um6p_if_campus.pkl + ONNX edge.",
        "Registre MLflow : um6p-anomaly-if → Production.",
        "Limite : unsupervised — pas de F1 terrain.",
    ])
    fit_full(s, nb_fig("13_isolation_forest.png"))
    cap_full(s, "Fig. IF — flags anomalies sur charge campus (notebook §6).")''',
    ),
    # Eraser pipeline — full bleed
    (
        '''    s = content(prs, 2, "Architecture Globale : CAMPUS Ω Digital Twin")
    fit_image(s, eraser_pipeline(), 0.25, 1.42, 12.8, 5.25)
    caption(s, 0.25, 6.68, 12.8,
            "Fig. Pipeline V2 (Eraser) — IoT · Medallion · Feast · LightGBM · Brain RAG · GCP Cloud Run.")''',
        '''    s = content(prs, 2, "Architecture Globale : CAMPUS Ω Digital Twin")
    fit_hero(s, eraser_pipeline())
    cap_hero(s, "Fig. Pipeline V2 (Eraser) — IoT · Medallion · Feast · LightGBM · Brain RAG · GCP Cloud Run.")''',
    ),
    # 3-up Kafka — split to 2 slides
    (
        '''    s = content(prs, 2, "Pipeline Data & AI — Kafka · FastAPI · MLflow")
    fit_image(s, shot_prefer("kafka_ui_v2_2026-08-02.png", "kafka_ui_topics.png"), 0.45, 1.45, 4.0, 4.85)
    caption(s, 0.45, 6.32, 4.0, "Kafka UI — topics raw_consumption / raw_weather.")
    fit_image(s, shot_prefer("fastapi_swagger_v2_2026-08-02.png", "fastapi_swagger_docs.png"), 4.6, 1.45, 4.0, 4.85)
    caption(s, 4.6, 6.32, 4.0, "FastAPI Swagger — /predict · /anomaly.")
    fit_image(s, shot_prefer("mlflow_ui_v2_2026-08-02.png", "mlflow_experiments.png"), 8.75, 1.45, 4.0, 4.85)
    caption(s, 8.75, 6.32, 4.0, "MLflow — expériences & registre Production.")''',
        '''    s = content(prs, 2, "Pipeline Data & AI — Kafka · FastAPI")
    fit_two(s, shot_prefer("kafka_ui_v2_2026-08-02.png", "kafka_ui_topics.png"), "left")
    cap_two(s, "Kafka UI — topics raw_consumption / raw_weather.", "left")
    fit_two(s, shot_prefer("fastapi_swagger_v2_2026-08-02.png", "fastapi_swagger_docs.png"), "right")
    cap_two(s, "FastAPI Swagger — /predict · /anomaly.", "right")

    s = content(prs, 2, "MLflow — expériences & registre Production")
    fit_hero(s, shot_prefer("mlflow_ui_v2_2026-08-02.png", "mlflow_experiments.png"))
    cap_hero(s, "MLflow — um6p-lightgbm-campus · um6p-anomaly-if stage Production.")''',
    ),
    # Cloud run two-up
    (
        '''    s = content(prs, 3, "Déploiement GCP Cloud Run")
    fit_image(s, shot("cloud_run_api_overview.png"), 0.45, 1.45, 6.2, 4.85)
    caption(s, 0.45, 6.32, 6.2, "Cloud Run — API overview (LightGBM campus · WAPE ~2,07 %).")
    fit_image(s, shot("cloud_run_predict_um6p.png"), 6.85, 1.45, 6.0, 4.85)
    caption(s, 6.85, 6.32, 6.0, "POST /predict — réponse charge campus prédite.")

    s = content(prs, 3, "Anomalies & drift en production")
    fit_image(s, shot("cloud_run_anomaly_detected.png"), 0.45, 1.45, 6.2, 4.85)
    caption(s, 0.45, 6.32, 6.2, "POST /anomaly — pic détecté (Isolation Forest).")
    fit_image(s, shot("cloud_run_anomaly_normal.png"), 6.85, 1.45, 6.0, 4.85)
    caption(s, 6.85, 6.32, 6.0, "POST /anomaly — régime nominal.")

    s = content(prs, 3, "Swagger live & registre MLflow")
    fit_image(s, shot("cloud_run_swagger_live.png"), 0.45, 1.45, 6.2, 4.85)
    caption(s, 0.45, 6.32, 6.2, "Swagger Cloud Run — docs interactives HTTPS.")
    fit_image(s, shot("mlflow_models_registry.png"), 6.85, 1.45, 6.0, 4.85)
    caption(s, 6.85, 6.32, 6.0, "MLflow — um6p-lightgbm-campus stage Production.")''',
        '''    s = content(prs, 3, "Déploiement GCP Cloud Run")
    fit_two(s, shot("cloud_run_api_overview.png"), "left")
    cap_two(s, "Cloud Run — API overview (LightGBM campus · WAPE ~2,07 %).", "left")
    fit_two(s, shot("cloud_run_predict_um6p.png"), "right")
    cap_two(s, "POST /predict — réponse charge campus prédite.", "right")

    s = content(prs, 3, "Anomalies & drift en production")
    fit_two(s, shot("cloud_run_anomaly_detected.png"), "left")
    cap_two(s, "POST /anomaly — pic détecté (Isolation Forest).", "left")
    fit_two(s, shot("cloud_run_anomaly_normal.png"), "right")
    cap_two(s, "POST /anomaly — régime nominal.", "right")

    s = content(prs, 3, "Swagger live & registre MLflow")
    fit_two(s, shot("cloud_run_swagger_live.png"), "left")
    cap_two(s, "Swagger Cloud Run — docs interactives HTTPS.", "left")
    fit_two(s, shot("mlflow_models_registry.png"), "right")
    cap_two(s, "MLflow — um6p-lightgbm-campus stage Production.", "right")''',
    ),
    # Grafana two-up
    (
        '''    s = content(prs, 4, "Supervision Grafana + Prometheus")
    fit_image(s, shot_prefer("grafana_dashboard_v2_2026-08-02.png", "grafana_smart_eng_api.png"), 0.55, 1.55, 6.1, 4.85)
    caption(s, 0.55, 6.45, 6.2, "Grafana — latence P50/P95 · predictions_total.")
    fit_image(s, shot("prometheus_predictions_total.png"), 6.85, 1.55, 6.0, 4.85)
    caption(s, 6.85, 6.45, 6.0, "Prometheus — job smart-eng-api.")''',
        '''    s = content(prs, 4, "Supervision Grafana + Prometheus")
    fit_two(s, shot_prefer("grafana_dashboard_v2_2026-08-02.png", "grafana_smart_eng_api.png"), "left")
    cap_two(s, "Grafana — latence P50/P95 · predictions_total.", "left")
    fit_two(s, shot("prometheus_predictions_total.png"), "right")
    cap_two(s, "Prometheus — job smart-eng-api.", "right")''',
    ),
    # Power BI — larger image
    (
        '''    s = content(prs, 4, "Couche analytique — Power BI")
    fit_image(s, shot("powerbi_overview.png"), 0.6, 1.65, 8.0, 4.5)
    caption(s, 0.6, 6.15, 8.0, "Power BI DirectQuery — schéma étoile PostgreSQL.")
    bullet_card(s, 8.85, 1.7, 3.9, 4.55, "Apports métier", [''',
        '''    s = content(prs, 4, "Couche analytique — Power BI")
    fit_hero(s, shot("powerbi_overview.png"))
    cap_hero(s, "Power BI DirectQuery — schéma étoile PostgreSQL.")

    s = content(prs, 4, "Power BI — apports métier")
    bullet_card(s, 0.55, 1.55, 12.2, 4.85, "Apports métier", [''',
    ),
    # Power BI detail two-up
    (
        '''    s = content(prs, 4, "Power BI — détail salles & forecast")
    fit_image(s, shot("powerbi_rooms.png"), 0.45, 1.45, 6.2, 4.85)
    caption(s, 0.45, 6.32, 6.2, "Power BI — vue salles campus.")
    fit_image(s, shot("powerbi_forecast_24h.png"), 6.85, 1.45, 6.0, 4.85)
    caption(s, 6.85, 6.32, 6.0, "Power BI — prévision 24h charge campus.")''',
        '''    s = content(prs, 4, "Power BI — détail salles & forecast")
    fit_two(s, shot("powerbi_rooms.png"), "left")
    cap_two(s, "Power BI — vue salles campus.", "left")
    fit_two(s, shot("powerbi_forecast_24h.png"), "right")
    cap_two(s, "Power BI — prévision 24h charge campus.", "right")''',
    ),
    # Command Center hero
    (
        '''        fit_image(s, cc, 0.55, 1.45, 12.2, 5.15)
        caption(s, 0.55, 6.62, 12.2,
                "Command Center (apps/command-center) — vue exécutive CAMPUS Ω · flux Medallion · KPI WAPE 2,07 %.")''',
        '''        fit_hero(s, cc)
        cap_hero(s, "Command Center (apps/command-center) — vue exécutive CAMPUS Ω · flux Medallion · KPI WAPE 2,07 %.")''',
    ),
    # Brain — split hero + bullets
    (
        '''    s = content(prs, 4, "PFE Brain — Graph-RAG + FlashRank")
    fit_image(s, shot_prefer("brain_chat_v2_2026-08-02.png", "chatbot_campus_advisor.png"), 0.55, 1.45, 6.2, 5.15)
    caption(s, 0.55, 6.62, 6.2, "Campus Energy Advisor — multi-agent Graph-RAG.")
    bullet_card(s, 7.0, 1.55, 5.75, 4.85, "Architecture Brain (apps/brain)", [''',
        '''    s = content(prs, 4, "PFE Brain — Campus Energy Advisor")
    fit_hero(s, shot_prefer("brain_chat_v2_2026-08-02.png", "chatbot_campus_advisor.png"))
    cap_hero(s, "Campus Energy Advisor — multi-agent Graph-RAG (port 8091).")

    s = content(prs, 4, "PFE Brain — Graph-RAG + FlashRank")
    bullet_card(s, 0.55, 1.55, 12.2, 4.85, "Architecture Brain (apps/brain)", [''',
    ),
]


def patch_file(path: Path) -> None:
    text = path.read_text(encoding="utf-8-sig")
    if "IMG_FULL" not in text:
        text = text.replace("SW, SH = 13.333, 7.5", "SW, SH = 13.333, 7.5" + LAYOUT_BLOCK, 1)
    if "def fit_full" not in text:
        if OLD_FIT not in text:
            raise SystemExit(f"fit_image block not found in {path.name}")
        text = text.replace(OLD_FIT, FIT_IMAGE_NEW, 1)
    for old, new in SLIDE_PATCHES:
        if old in text:
            text = text.replace(old, new, 1)
        elif new[:60] in text:
            print(f"  already patched: {path.name} ({old[:40]}...)")
        else:
            print(f"  WARN missing block in {path.name}: {old[:50]}...")
    path.write_text(text, encoding="utf-8")
    print(f"Patched {path.name}")


def main() -> None:
    for target in TARGETS:
        if target.is_file():
            patch_file(target)
        else:
            print(f"Skip missing {target}")


if __name__ == "__main__":
    main()

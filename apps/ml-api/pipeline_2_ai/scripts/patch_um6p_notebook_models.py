"""Patch UM6P notebook: more models + enriched weather features (same dates)."""
from __future__ import annotations

import json
from pathlib import Path

nb_path = Path(__file__).resolve().parents[1] / "UM6P_Benguerir_SmartCampus_Energy_ML.ipynb"
nb = json.loads(nb_path.read_text(encoding="utf-8"))


def src_cell(source: str, cell_type: str = "code") -> dict:
    lines = source.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cell = {
        "cell_type": cell_type,
        "metadata": {},
        "source": lines,
    }
    if cell_type == "code":
        cell["outputs"] = []
        cell["execution_count"] = None
    return cell


# --- patch setup cell 2 ---
setup = "".join(nb["cells"][2]["source"])
old_imp = """from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler"""
new_imp = """from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    IsolationForest,
    RandomForestRegressor,
)
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

try:
    import lightgbm as lgb
    HAS_LGBM = True
except Exception:
    HAS_LGBM = False"""
if old_imp not in setup:
    raise SystemExit("setup imports not found")
setup = setup.replace(old_imp, new_imp)

old_from = """from features.um6p_preprocessing import (  # noqa: E402
    TARGET,
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    filter_sensor_outages,
    suggest_contamination,
    summarize_zero_load_by_month,
)"""
new_from = """from features.um6p_preprocessing import (  # noqa: E402
    TARGET,
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    filter_sensor_outages,
    merge_benguerir_weather,
    suggest_contamination,
    summarize_zero_load_by_month,
)"""
if old_from not in setup:
    raise SystemExit("preprocessing import block not found")
setup = setup.replace(old_from, new_from)
if "HAS_LGBM" not in setup[-500:]:
    setup = setup.rstrip() + '\nprint("LightGBM:", HAS_LGBM)\n'
nb["cells"][2]["source"] = setup.splitlines(keepends=True)
nb["cells"][2]["outputs"] = []
nb["cells"][2]["execution_count"] = None

# --- patch load cell 4 ---
load_lines = nb["cells"][4]["source"]
load_txt = "".join(load_lines)
if "merge_benguerir_weather" not in load_txt:
    new_lines = []
    done = False
    for line in load_lines:
        new_lines.append(line)
        if (not done) and "read_csv(TIMELINE)" in line:
            new_lines.append(
                "# Enrich with Benguerir weather (same 2024-01-01 → 2025-12-31 hourly grid)\n"
            )
            new_lines.append("raw = merge_benguerir_weather(raw, WEATHER)\n")
            new_lines.append(
                'print("Weather merge: wind_speed=", "wind_speed" in raw.columns, '
                '"| n_cols=", len(raw.columns))\n'
            )
            done = True
    if not done:
        raise SystemExit("raw read_csv(TIMELINE) line not found")
    nb["cells"][4]["source"] = new_lines
    nb["cells"][4]["outputs"] = []
    nb["cells"][4]["execution_count"] = None

# --- markdown 22 ---
nb["cells"][22] = src_cell(
    """### 5.2 Multi-modèles (mêmes dates / même split)

Même fenêtre opérationnelle (`≥ 2024-05-15`, load `> 1 kW`) et **même split temporel 80/20**.

| Famille | Modèles |
|---|---|
| Baseline | Persistence `load_lag_1h` |
| Linéaire | Ridge, ElasticNet |
| Bagging | RandomForest, ExtraTrees |
| Boosting | HistGradientBoosting, LightGBM, **XGBoost** |

Features enrichies (mêmes données) : `HDD`/`CDD`, `doy_sin/cos`, `temp_x_humidity`, `wind_speed` (météo Benguerir).
""",
    "markdown",
)

# --- code 23 multi-model ---
nb["cells"][23] = src_cell(
    """# --- Train ALL campus-load models on the SAME temporal split ---
fitted = {}  # name -> model pack

# 1) Baseline
pred_base = X_te["load_lag_1h"].to_numpy()
pred_base_tr = X_tr["load_lag_1h"].to_numpy()
fitted["Baseline (lag_1h)"] = {
    "model": None,
    "pred_te": pred_base,
    "pred_tr": pred_base_tr,
    "met_te": eval_reg(y_te, pred_base),
    "met_tr": eval_reg(y_tr, pred_base_tr),
    "color": "#888888",
}

# 2) Linear
ridge = Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=1.0))])
ridge.fit(X_tr, y_tr)
fitted["Ridge"] = {
    "model": ridge,
    "pred_te": ridge.predict(X_te),
    "pred_tr": ridge.predict(X_tr),
    "color": "#3D5A80",
}
fitted["Ridge"]["met_te"] = eval_reg(y_te, fitted["Ridge"]["pred_te"])
fitted["Ridge"]["met_tr"] = eval_reg(y_tr, fitted["Ridge"]["pred_tr"])

enet = Pipeline([
    ("scaler", StandardScaler()),
    ("model", ElasticNet(alpha=0.05, l1_ratio=0.3, max_iter=5000, random_state=42)),
])
enet.fit(X_tr, y_tr)
fitted["ElasticNet"] = {
    "model": enet,
    "pred_te": enet.predict(X_te),
    "pred_tr": enet.predict(X_tr),
    "color": "#98C1D9",
}
fitted["ElasticNet"]["met_te"] = eval_reg(y_te, fitted["ElasticNet"]["pred_te"])
fitted["ElasticNet"]["met_tr"] = eval_reg(y_tr, fitted["ElasticNet"]["pred_tr"])

# 3) Bagging
rf = RandomForestRegressor(
    n_estimators=250, max_depth=14, min_samples_leaf=2,
    n_jobs=-1, random_state=42,
)
rf.fit(X_tr, y_tr)
fitted["RandomForest"] = {
    "model": rf,
    "pred_te": rf.predict(X_te),
    "pred_tr": rf.predict(X_tr),
    "color": "#2A9D8F",
}
fitted["RandomForest"]["met_te"] = eval_reg(y_te, fitted["RandomForest"]["pred_te"])
fitted["RandomForest"]["met_tr"] = eval_reg(y_tr, fitted["RandomForest"]["pred_tr"])

et = ExtraTreesRegressor(
    n_estimators=250, max_depth=14, min_samples_leaf=2,
    n_jobs=-1, random_state=42,
)
et.fit(X_tr, y_tr)
fitted["ExtraTrees"] = {
    "model": et,
    "pred_te": et.predict(X_te),
    "pred_tr": et.predict(X_tr),
    "color": "#264653",
}
fitted["ExtraTrees"]["met_te"] = eval_reg(y_te, fitted["ExtraTrees"]["pred_te"])
fitted["ExtraTrees"]["met_tr"] = eval_reg(y_tr, fitted["ExtraTrees"]["pred_tr"])

# 4) Boosting
hgb = HistGradientBoostingRegressor(
    max_depth=6, learning_rate=0.06, max_iter=350, random_state=42,
)
hgb.fit(X_tr, y_tr)
fitted["HistGBM"] = {
    "model": hgb,
    "pred_te": hgb.predict(X_te),
    "pred_tr": hgb.predict(X_tr),
    "color": "#E9C46A",
}
fitted["HistGBM"]["met_te"] = eval_reg(y_te, fitted["HistGBM"]["pred_te"])
fitted["HistGBM"]["met_tr"] = eval_reg(y_tr, fitted["HistGBM"]["pred_tr"])

if HAS_LGBM:
    lgbm = lgb.LGBMRegressor(
        n_estimators=400, learning_rate=0.05, max_depth=6,
        subsample=0.85, colsample_bytree=0.85, random_state=42, n_jobs=-1,
        verbosity=-1,
    )
    lgbm.fit(X_tr, y_tr)
    fitted["LightGBM"] = {
        "model": lgbm,
        "pred_te": lgbm.predict(X_te),
        "pred_tr": lgbm.predict(X_tr),
        "color": "#F4A261",
    }
    fitted["LightGBM"]["met_te"] = eval_reg(y_te, fitted["LightGBM"]["pred_te"])
    fitted["LightGBM"]["met_tr"] = eval_reg(y_tr, fitted["LightGBM"]["pred_tr"])

xgb_model = xgb.XGBRegressor(
    n_estimators=400, max_depth=6, learning_rate=0.05,
    subsample=0.85, colsample_bytree=0.85, min_child_weight=3,
    reg_lambda=1.0, random_state=42, n_jobs=-1,
)
xgb_model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)
fitted["XGBoost"] = {
    "model": xgb_model,
    "pred_te": xgb_model.predict(X_te),
    "pred_tr": xgb_model.predict(X_tr),
    "color": "#E76F51",
}
fitted["XGBoost"]["met_te"] = eval_reg(y_te, fitted["XGBoost"]["pred_te"])
fitted["XGBoost"]["met_tr"] = eval_reg(y_tr, fitted["XGBoost"]["pred_tr"])

# Back-compat aliases used by later cells
pred_ridge = fitted["Ridge"]["pred_te"]
pred_xgb = fitted["XGBoost"]["pred_te"]
met_base = fitted["Baseline (lag_1h)"]["met_te"]
met_ridge = fitted["Ridge"]["met_te"]
met_xgb = fitted["XGBoost"]["met_te"]
ridge = fitted["Ridge"]["model"]

results_fc = pd.DataFrame([
    {"model": name, **pack["met_te"]} for name, pack in fitted.items()
]).set_index("model").sort_values("WAPE_%")
display(results_fc)
print(f"Meilleur WAPE TEST: {results_fc['WAPE_%'].idxmin()} -> {results_fc['WAPE_%'].min()}%")
print(f"n_features={len(FEATURES)} | Train={len(X_tr):,} | Test={len(X_te):,}")
print("Features:", FEATURES)
"""
)

# --- overfit cell 25 ---
nb["cells"][25] = src_cell(
    """# Train vs Test for ALL models (over/underfitting control)
rows = []
for name, pack in fitted.items():
    m_tr, m_te = pack["met_tr"], pack["met_te"]
    gap_wape = m_te["WAPE_%"] - m_tr["WAPE_%"]
    gap_r2 = m_tr["R2"] - m_te["R2"]
    if m_tr["WAPE_%"] > 8 and m_te["WAPE_%"] > 8:
        verdict = "UNDERFIT"
    elif gap_wape > 2.0 or gap_r2 > 0.08:
        verdict = "OVERFIT risque"
    elif gap_wape < 1.5 and m_te["WAPE_%"] < 5:
        verdict = "BON FIT"
    else:
        verdict = "ACCEPTABLE"
    rows.append({
        "model": name,
        "WAPE_train": m_tr["WAPE_%"],
        "WAPE_test": m_te["WAPE_%"],
        "gap_WAPE": round(gap_wape, 3),
        "R2_train": m_tr["R2"],
        "R2_test": m_te["R2"],
        "gap_R2": round(gap_r2, 4),
        "RMSE_test": m_te["RMSE"],
        "verdict": verdict,
    })

fit_table = pd.DataFrame(rows).set_index("model").sort_values("WAPE_test")
display(fit_table)

print("\\n=== Lecture jury ===")
for name, row in fit_table.iterrows():
    print(f"- {name}: gap_WAPE={row['gap_WAPE']} pts | {row['verdict']}")

fig, ax = plt.subplots(figsize=(10, 4.5))
x = np.arange(len(fit_table))
w = 0.35
ax.bar(x - w / 2, fit_table["WAPE_train"], w, label="Train", color="#1B4965")
ax.bar(x + w / 2, fit_table["WAPE_test"], w, label="Test", color="#E76F51")
ax.set_xticks(x)
ax.set_xticklabels(fit_table.index, rotation=25, ha="right")
ax.set_ylabel("WAPE %")
ax.set_title("WAPE Train vs Test — tous les modeles (meme split)")
ax.legend()
plt.tight_layout()
plt.show()

top4 = list(results_fc.head(4).index)
fig, axes = plt.subplots(2, 2, figsize=(11, 8))
for ax, name in zip(axes.ravel(), top4):
    p_te = np.asarray(fitted[name]["pred_te"], dtype=float)
    ax.scatter(y_te, p_te, s=4, alpha=0.25, c=fitted[name]["color"])
    lim = [float(min(y_te.min(), p_te.min())), float(max(y_te.max(), p_te.max()))]
    ax.plot(lim, lim, "--", color="#9B2226", lw=1)
    ax.set_title(f"{name} — TEST (WAPE {fitted[name]['met_te']['WAPE_%']}%)")
    ax.set_xlabel("y")
    ax.set_ylabel("yhat")
plt.tight_layout()
plt.show()
"""
)

# --- comparison cell 27 ---
nb["cells"][27] = src_cell(
    """fig, axes = plt.subplots(2, 2, figsize=(13, 8))

results_fc[["WAPE_%", "RMSE", "MAE"]].plot(kind="bar", ax=axes[0, 0], rot=25)
axes[0, 0].set_title("Erreurs TEST (plus bas = mieux)")
axes[0, 0].set_ylabel("valeur")
axes[0, 0].legend(fontsize=7)
axes[0, 0].tick_params(axis="x", labelsize=8)

results_fc["R2"].plot(kind="bar", ax=axes[0, 1], color="#E76F51", rot=25)
axes[0, 1].set_ylim(max(0.8, float(results_fc["R2"].min()) - 0.05), 1.01)
axes[0, 1].set_title("R² TEST (plus haut = mieux)")
axes[0, 1].tick_params(axis="x", labelsize=8)

n_week = min(24 * 7, len(y_te))
t_idx = np.arange(n_week)
axes[1, 0].plot(t_idx, y_te.to_numpy()[:n_week], color="#1B4965", lw=1.4, label="reel")
for name in ["Baseline (lag_1h)", "Ridge", "LightGBM", "XGBoost"]:
    if name in fitted:
        axes[1, 0].plot(
            t_idx, np.asarray(fitted[name]["pred_te"])[:n_week],
            lw=0.95, alpha=0.85, label=name, color=fitted[name]["color"],
        )
axes[1, 0].set_title("1 semaine TEST — reel vs modeles cles")
axes[1, 0].set_xlabel("heure")
axes[1, 0].set_ylabel("kW")
axes[1, 0].legend(fontsize=7, ncol=2)

results_fc["WAPE_%"].sort_values().plot(kind="barh", ax=axes[1, 1], color="#1B4965")
axes[1, 1].set_title("Classement WAPE % (TEST)")
axes[1, 1].set_xlabel("WAPE %")

plt.tight_layout()
plt.show()

best = results_fc["WAPE_%"].idxmin()
base_name = "Baseline (lag_1h)"
gain = results_fc.loc[base_name, "WAPE_%"] - results_fc.loc[best, "WAPE_%"]
print(f"Gagnant TEST : {best} (WAPE={results_fc.loc[best, 'WAPE_%']}%)")
print(f"Gain vs Baseline : -{gain:.2f} pts WAPE")
"""
)

pole_md = src_cell(
    """### 5.5 Autres cibles — charge par pôle (mêmes dates)

Même matrice / même fenêtre / même split 80/20. Cibles secondaires = `gu_load_kw`,
`science_load_kw`, `engineering_load_kw` (données déjà dans le jumeau UM6P).

Modèle : **XGBoost** par pôle (comparaison rapide vs campus).
""",
    "markdown",
)

pole_code = src_cell(
    """POLE_TARGETS = [c for c in ("gu_load_kw", "science_load_kw", "engineering_load_kw") if c in feat_df.columns]
pole_results = []
pole_models = {}

for tgt in POLE_TARGETS:
    y_tr_p = train[tgt]
    y_te_p = test[tgt]
    m = xgb.XGBRegressor(
        n_estimators=250, max_depth=5, learning_rate=0.06,
        subsample=0.85, colsample_bytree=0.85, random_state=42, n_jobs=-1,
    )
    m.fit(X_tr, y_tr_p, verbose=False)
    pred = m.predict(X_te)
    met = eval_reg(y_te_p, pred)
    pole_models[tgt] = m
    pole_results.append({"target": tgt, **met, "mean_kw_test": round(float(y_te_p.mean()), 1)})

pole_table = pd.DataFrame(pole_results).set_index("target")
display(pole_table)

fig, axes = plt.subplots(1, max(len(POLE_TARGETS), 1), figsize=(4.2 * max(len(POLE_TARGETS), 1), 3.6))
if len(POLE_TARGETS) == 1:
    axes = [axes]
for ax, tgt in zip(axes, POLE_TARGETS):
    pred = pole_models[tgt].predict(X_te)
    ax.scatter(test[tgt], pred, s=4, alpha=0.25, c="#1B4965")
    lim = [float(test[tgt].min()), float(test[tgt].max())]
    ax.plot(lim, lim, "--", color="#9B2226", lw=1)
    ax.set_title(f"{tgt}\\nWAPE {pole_table.loc[tgt, 'WAPE_%']}%")
    ax.set_xlabel("y")
    ax.set_ylabel("yhat")
plt.tight_layout()
plt.show()

print("Poles forecastes sur la MEME fenetre operationnelle que le campus.")
"""
)

idx6 = None
for i, c in enumerate(nb["cells"]):
    s = "".join(c.get("source", []))
    if s.strip().startswith("## 6."):
        idx6 = i
        break
if idx6 is None:
    raise SystemExit("section 6 not found")

# avoid double-insert if re-run
already = any("5.5 Autres cibles" in "".join(c.get("source", [])) for c in nb["cells"])
if not already:
    nb["cells"][idx6:idx6] = [pole_md, pole_code]

for i, c in enumerate(nb["cells"]):
    s = "".join(c.get("source", []))
    if "bundle_xgb" in s and "joblib.dump" in s:
        nb["cells"][i] = src_cell(
            """bundle_xgb = {
    "model": xgb_model,
    "features": FEATURES,
    "metrics": met_xgb,
    "target": TARGET,
    "compare": results_fc.to_dict(orient="index"),
    "fit_table": fit_table.to_dict(orient="index"),
    "preprocess_report": fc_report,
    "date_window": {
        "operational_start": "2024-05-15",
        "train_min": str(train["event_ts"].min()),
        "train_max": str(train["event_ts"].max()),
        "test_min": str(test["event_ts"].min()),
        "test_max": str(test["event_ts"].max()),
    },
}
path_xgb = ARTIFACTS / "um6p_xgb_campus.pkl"
path_feat = ARTIFACTS / "um6p_features_sample.parquet"
path_cmp = ARTIFACTS / "um6p_model_comparison.csv"
joblib.dump(bundle_xgb, path_xgb)
feat_df.head(5000).to_parquet(path_feat, index=False)
results_fc.to_csv(path_cmp)
fit_table.to_csv(ARTIFACTS / "um6p_train_test_fit.csv")
if "pole_table" in dir():
    pole_table.to_csv(ARTIFACTS / "um6p_pole_forecast.csv")
    joblib.dump(
        {"models": pole_models, "features": FEATURES, "metrics": pole_table.to_dict(orient="index")},
        ARTIFACTS / "um6p_xgb_poles.pkl",
    )
anom_df.head(5000).to_parquet(ARTIFACTS / "um6p_anomaly_sample.parquet", index=False)

for name in ("LightGBM", "RandomForest", "HistGBM"):
    if name in fitted and fitted[name]["model"] is not None:
        safe = name.lower()
        joblib.dump(
            {"model": fitted[name]["model"], "features": FEATURES, "metrics": fitted[name]["met_te"]},
            ARTIFACTS / f"um6p_{safe}_campus.pkl",
        )

print("Saved:")
for pth in sorted(ARTIFACTS.glob("um6p_*")):
    print(" ", pth.name, "|", pth.stat().st_size, "bytes")

print("\\n--- Forecast ranking (TEST) ---")
display(results_fc)
print("\\n--- Fit control ---")
display(fit_table)
print("\\n--- Outage validation ---")
display(results_pass)
"""
        )
        break

for i, c in enumerate(nb["cells"]):
    s = "".join(c.get("source", []))
    if s.strip().startswith("## 8."):
        nb["cells"][i] = src_cell(
            """## 8. Récapitulatif soutenance

| Bloc | Résultat |
|---|---|
| Dataset | Jumeau UM6P 2024–2025 · même grille horaire · + vent Benguerir |
| Fenêtre | `≥ 2024-05-15` · load `> 1` kW · ~14 k h clean |
| Features | lags/rolling + HDD/CDD + doy + humidity/wind |
| Modèles campus | Baseline, Ridge, ElasticNet, RF, ExtraTrees, HistGBM, LightGBM, **XGBoost** |
| Poles | XGBoost sur GU / Science / Engineering (mêmes dates) |
| Fit | table Train vs Test multi-modèles |
| IF | Anomalies opérationnelles · MLflow + ONNX |
| Artefacts | `um6p_xgb_campus.pkl`, comparaison CSV, poles pkl |

**Message jury (1 phrase)**  
Sur le jumeau UM6P (même fenêtre post-outage), plusieurs modèles sont comparés en split temporel ;
XGBoost / LightGBM ~2 % WAPE et Isolation Forest détecte des écarts opérationnels — prêt pour compteurs réels.

**Limites** — pas de meters réels · IF sans labels terrain · contamination ~1 %.
""",
            "markdown",
        )
        break

nb_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("OK", nb_path)
print("cells", len(nb["cells"]))

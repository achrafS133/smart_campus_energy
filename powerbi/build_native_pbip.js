/*
 * build_native_pbip.js
 * Generates a NATIVE Power BI Project (PBIP) with the enhanced report format (PBIR)
 * for the CAMPUS Omega energy digital twin, targeting Power BI Desktop 2.155+.
 *
 * - Semantic model (TMDL) is copied from the verified campus_energy_CLEAN.pbix extract
 *   (8 CSV tables + auto date tables + relationships) and enriched with DAX measures.
 * - Report (PBIR) is authored as schema-valid JSON: 4 pages, UM6P theme, titled visuals.
 *
 * Run:  node powerbi/build_native_pbip.js
 */
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, ".."); // PFE_IDEA
const SRC_MODEL = path.join(ROOT, "_tmp_clean_extract", "Model");
const OUT = path.join(ROOT, "powerbi", "campus_energy"); // deliverable folder
const REPORT_DIR = path.join(OUT, "campus_energy.Report");
const MODEL_DIR = path.join(OUT, "campus_energy.SemanticModel");
const THEME_GUID = "b7e1c2d3a4f5"; // stable suffix for cache-busting
const THEME_FILE = `UM6P_Campus-${THEME_GUID}.json`;

const VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json";
const PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json";

function rmrf(p) { if (fs.existsSync(p)) fs.rmSync(p, { recursive: true, force: true }); }
function mkdir(p) { fs.mkdirSync(p, { recursive: true }); }
function writeJson(p, obj) { mkdir(path.dirname(p)); fs.writeFileSync(p, JSON.stringify(obj, null, 2), "utf8"); }
function writeText(p, txt) { mkdir(path.dirname(p)); fs.writeFileSync(p, txt, "utf8"); }
function guid() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => {
    const r = (Math.random() * 16) | 0; const v = c === "x" ? r : (r & 0x3) | 0x8; return v.toString(16);
  });
}

// ---------------------------------------------------------------------------
// 0. Backup any pre-existing pbi-tools PbixProj artifacts (untracked, regenerable)
// ---------------------------------------------------------------------------
const BACKUP = path.join(OUT, "_pbixproj_backup");
if (fs.existsSync(OUT)) {
  const legacy = ["Report", "Model", "StaticResources", ".pbixproj.json",
    "DiagramLayout.json", "ReportMetadata.json", "ReportSettings.json", "Version.txt"];
  const anyLegacy = legacy.some(n => fs.existsSync(path.join(OUT, n)));
  if (anyLegacy) {
    mkdir(BACKUP);
    for (const n of legacy) {
      const s = path.join(OUT, n);
      if (fs.existsSync(s)) { const d = path.join(BACKUP, n); rmrf(d); fs.renameSync(s, d); }
    }
  }
}
// fresh report + model dirs
rmrf(REPORT_DIR);
rmrf(MODEL_DIR);
mkdir(REPORT_DIR);
mkdir(MODEL_DIR);

// ---------------------------------------------------------------------------
// 1. SEMANTIC MODEL (TMDL)
// ---------------------------------------------------------------------------
const MODEL_DEF = path.join(MODEL_DIR, "definition");
fs.cpSync(SRC_MODEL, MODEL_DEF, { recursive: true });

// pbi-tools extracts TMDL with a UTF-8 BOM; Desktop rejects the whole project
// ("Only text with UTF8 encoding without BOM is supported"). Strip on copy.
(function stripBoms(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) { stripBoms(p); continue; }
    const buf = fs.readFileSync(p);
    if (buf.length >= 3 && buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) {
      fs.writeFileSync(p, buf.subarray(3));
    }
  }
})(MODEL_DEF);

// rename database from campus_energy_CLEAN -> campus_energy
const dbPath = path.join(MODEL_DEF, "database.tmdl");
writeText(dbPath, "database campus_energy\n\tcompatibilityLevel: 1600\n");

// Overwrite KPIs.tmdl with the full DAX measure set (existing 6 + new)
const kpis = `table KPIs

	measure 'WAPE Production' = MAX(model_metrics_summary[wape_pct])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'RMSE Production' = MAX(model_metrics_summary[rmse])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'MAE Production' = MAX(model_metrics_summary[mae])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'R2 Production' = MAX(model_metrics_summary[r2])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Features Count' = MAX(model_metrics_summary[n_features])
		formatString: 0

	measure 'Modèle Production' = MAX(model_metrics_summary[model_name])

	measure 'Stage Production' = MAX(model_metrics_summary[model_stage])

	measure 'Statut API' = MAX(model_metrics_summary[api_status])

	measure 'Stack OK' = IF(MAX(model_metrics_summary[model_loaded]) = TRUE() && MAX(model_metrics_summary[anomaly_loaded]) = TRUE() && MAX(model_metrics_summary[telemetry_loop]) = TRUE() && MAX(model_metrics_summary[api_status]) = "healthy", "Stack UP", "Stack DOWN")

	measure 'Charge Actuelle kW' = MAXX(TOPN(1, um6p_gold_sample, um6p_gold_sample[event_ts], DESC), um6p_gold_sample[campus_load_kw])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Charge Moyenne kW' = AVERAGE(um6p_gold_sample[campus_load_kw])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Charge Max kW' = MAX(um6p_gold_sample[campus_load_kw])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Observations Gold' = COUNTROWS(um6p_gold_sample)
		formatString: 0

	measure 'PSI Max Global' = MAXX(FILTER(drift_features, drift_features[feature] = ""), drift_features[max_psi])
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Drift Statut Global' = MAXX(FILTER(drift_features, drift_features[feature] = ""), drift_features[overall_status])

	measure 'Features Drift Significant' = COUNTROWS(FILTER(drift_features, drift_features[feature] <> "" && drift_features[status] = "significant"))
		formatString: 0

	measure 'Anomalies Count' = CALCULATE(MAX(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "n_anomalies")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Anomaly Rate' = CALCULATE(MAX(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "anomaly_rate")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Anomaly Rate Pct' = [Anomaly Rate] * 100
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Mean Load Normal' = CALCULATE(MAX(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "mean_load_normal")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Mean Load Anomaly' = CALCULATE(MAX(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "mean_load_anomaly")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Runs MLflow' = DISTINCTCOUNT(mlflow_runs[run_id])
		formatString: 0

	measure 'Meilleur WAPE Entraînement' = CALCULATE(MIN(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "WAPE_pct")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Prédictions Total' = CALCULATE(MAX(api_prometheus_metrics[value]), api_prometheus_metrics[metric_name] = "predictions_total")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	measure 'Anomaly Checks Total' = CALCULATE(MAX(api_prometheus_metrics[value]), api_prometheus_metrics[metric_name] = "anomaly_checks_total")
		annotation PBI_FormatHint = {"isGeneralNumber":true}

	column x
		formatString: 0
		summarizeBy: sum
		isNameInferred
		sourceColumn: [x]

		annotation SummarizationSetBy = Automatic

	partition KPIs = calculated
		mode: import
		source = ROW("x", 1)

	annotation PBI_Id = 57216a8a9fd748dd9a673fdd7a631be3
`;
writeText(path.join(MODEL_DEF, "tables", "KPIs.tmdl"), kpis);

// definition.pbism + .platform for the semantic model
writeJson(path.join(MODEL_DIR, "definition.pbism"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
  version: "4.0",
  settings: {}
});
writeJson(path.join(MODEL_DIR, ".platform"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
  metadata: { type: "SemanticModel", displayName: "campus_energy" },
  config: { version: "2.0", logicalId: guid() }
});

// ---------------------------------------------------------------------------
// 2. REPORT (PBIR)
// ---------------------------------------------------------------------------
const REPORT_DEF = path.join(REPORT_DIR, "definition");

// .platform + definition.pbir
writeJson(path.join(REPORT_DIR, ".platform"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
  metadata: { type: "Report", displayName: "campus_energy" },
  config: { version: "2.0", logicalId: guid() }
});
writeJson(path.join(REPORT_DIR, "definition.pbir"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
  version: "4.0",
  datasetReference: { byPath: { path: "../campus_energy.SemanticModel" } }
});

// version.json
writeJson(path.join(REPORT_DEF, "version.json"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
  version: "2.0.0"
});

// Theme (RegisteredResources custom theme)
const theme = JSON.parse(fs.readFileSync(path.join(__dirname, "um6p_theme_source.json"), "utf8"));
writeJson(path.join(REPORT_DIR, "StaticResources", "RegisteredResources", THEME_FILE), theme);

// report.json
const pageIds = {
  exec: "0a1b2c3d4e5f60718293",
  mlops: "1a2b3c4d5e6f708192a3",
  drift: "2a3b4c5d6e7f8091a2b3",
  iot: "3a4b5c6d7e8f9001a2b3"
};
writeJson(path.join(REPORT_DEF, "report.json"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.0.0/schema.json",
  layoutOptimization: "None",
  themeCollection: {
    customTheme: { name: THEME_FILE, reportVersionAtImport: "5.55", type: "RegisteredResources" }
  },
  resourcePackages: [
    {
      name: "RegisteredResources",
      type: "RegisteredResources",
      items: [{ name: THEME_FILE, path: THEME_FILE, type: "CustomTheme" }]
    }
  ],
  settings: { useStylableVisualContainerHeader: true, defaultDrillFilterOtherVisuals: true },
  annotations: [{ name: "defaultPage", value: pageIds.exec }]
});

// pages.json
writeJson(path.join(REPORT_DEF, "pages", "pages.json"), {
  $schema: "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
  pageOrder: [pageIds.exec, pageIds.mlops, pageIds.drift, pageIds.iot],
  activePageName: pageIds.exec
});

// ---- visual builders -------------------------------------------------------
let vcount = 0;
function vname() { vcount++; return (vcount.toString(16).padStart(4, "0") + "a1b2c3d4e5f6a7b8").slice(0, 20); }

function measureField(measure) {
  return { Measure: { Expression: { SourceRef: { Entity: "KPIs" } }, Property: measure } };
}
function columnField(entity, col) {
  return { Column: { Expression: { SourceRef: { Entity: entity } }, Property: col } };
}
function sumAgg(entity, col) {
  return { Aggregation: { Expression: { Column: { Expression: { SourceRef: { Entity: entity } }, Property: col } }, Function: 0 } };
}

function vco(title) {
  return {
    title: [{ properties: {
      show: { expr: { Literal: { Value: "true" } } },
      text: { expr: { Literal: { Value: `'${title}'` } } },
      fontColor: { solid: { color: { expr: { Literal: { Value: "'#003366'" } } } } },
      fontSize: { expr: { Literal: { Value: "13D" } } },
      bold: { expr: { Literal: { Value: "true" } } }
    } }],
    background: [{ properties: {
      show: { expr: { Literal: { Value: "true" } } },
      color: { solid: { color: { expr: { Literal: { Value: "'#FFFFFF'" } } } } },
      transparency: { expr: { Literal: { Value: "0D" } } }
    } }],
    border: [{ properties: {
      show: { expr: { Literal: { Value: "true" } } },
      color: { solid: { color: { expr: { Literal: { Value: "'#D6DEE8'" } } } } },
      radius: { expr: { Literal: { Value: "6D" } } }
    } }]
  };
}

function cardVisual(pos, measures, title) {
  return {
    $schema: VC_SCHEMA,
    name: vname(),
    position: { x: pos.x, y: pos.y, z: pos.z || 1000, height: pos.h, width: pos.w, tabOrder: pos.z || 1000 },
    visual: {
      visualType: "cardVisual",
      query: { queryState: { Data: { projections: measures.map(m => ({
        field: measureField(m), queryRef: `KPIs.${m}`, nativeQueryRef: m
      })) } } },
      visualContainerObjects: title ? vco(title) : undefined
    }
  };
}

function chartVisual(type, pos, category, ySpec, title) {
  // ySpec: array of {entity,col} aggregated with SUM
  return {
    $schema: VC_SCHEMA,
    name: vname(),
    position: { x: pos.x, y: pos.y, z: pos.z || 1000, height: pos.h, width: pos.w, tabOrder: pos.z || 1000 },
    visual: {
      visualType: type,
      query: {
        queryState: {
          Category: { projections: [{
            field: columnField(category.entity, category.col),
            queryRef: `${category.entity}.${category.col}`,
            nativeQueryRef: category.col,
            active: true
          }] },
          Y: { projections: ySpec.map(y => ({
            field: sumAgg(y.entity, y.col),
            queryRef: `Sum(${y.entity}.${y.col})`,
            nativeQueryRef: `Sum of ${y.col}`
          })) }
        }
      },
      objects: {
        categoryAxis: [{ properties: { show: { expr: { Literal: { Value: "true" } } },
          labelColor: { solid: { color: { expr: { Literal: { Value: "'#1a1a2e'" } } } } } } }],
        valueAxis: [{ properties: { show: { expr: { Literal: { Value: "true" } } },
          labelColor: { solid: { color: { expr: { Literal: { Value: "'#1a1a2e'" } } } } } } }]
      },
      visualContainerObjects: vco(title)
    }
  };
}

function tableVisual(pos, entity, cols, title) {
  return {
    $schema: VC_SCHEMA,
    name: vname(),
    position: { x: pos.x, y: pos.y, z: pos.z || 1000, height: pos.h, width: pos.w, tabOrder: pos.z || 1000 },
    visual: {
      visualType: "tableEx",
      query: { queryState: { Values: { projections: cols.map(c => ({
        field: columnField(entity, c), queryRef: `${entity}.${c}`, nativeQueryRef: c
      })) } } },
      objects: {
        columnHeaders: [{ properties: {
          columnAdjustment: { expr: { Literal: { Value: "'growToFit'" } } },
          autoSizeColumnWidth: { expr: { Literal: { Value: "true" } } }
        } }]
      },
      visualContainerObjects: vco(title)
    }
  };
}

function titleBox(pos, text, subtitle) {
  const runs = [{ value: text, textStyle: { fontFamily: "Segoe UI Semibold", fontSize: "24px", color: "#003366" } }];
  const paragraphs = [{ textRuns: runs, horizontalTextAlignment: "left" }];
  if (subtitle) {
    paragraphs.push({ textRuns: [{ value: subtitle, textStyle: { fontFamily: "Segoe UI", fontSize: "13px", color: "#1a1a2e" } }], horizontalTextAlignment: "left" });
  }
  return {
    $schema: VC_SCHEMA,
    name: vname(),
    position: { x: pos.x, y: pos.y, z: pos.z || 0, height: pos.h, width: pos.w, tabOrder: 0 },
    visual: {
      visualType: "textbox",
      objects: { general: [{ properties: { paragraphs } }] },
      visualContainerObjects: {
        background: [{ properties: { show: { expr: { Literal: { Value: "false" } } } } }],
        border: [{ properties: { show: { expr: { Literal: { Value: "false" } } } } }]
      }
    }
  };
}

function writePage(id, displayName, visuals) {
  writeJson(path.join(REPORT_DEF, "pages", id, "page.json"), {
    $schema: PAGE_SCHEMA,
    name: id,
    displayName,
    displayOption: "FitToPage",
    height: 720,
    width: 1280
  });
  for (const v of visuals) {
    writeJson(path.join(REPORT_DEF, "pages", id, "visuals", v.name, "visual.json"), v);
  }
}

// ---- PAGE 1 : Executive ----------------------------------------------------
writePage(pageIds.exec, "Executive", [
  titleBox({ x: 24, y: 16, w: 1000, h: 64 },
    "CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir",
    "Modèle Production LightGBM · WAPE 2,07 % · 23 features · Stage MLflow Production"),
  cardVisual({ x: 24, y: 96, w: 1232, h: 120 },
    ["WAPE Production", "Charge Actuelle kW", "Anomalies Count", "PSI Max Global"],
    "KPIs Production"),
  cardVisual({ x: 24, y: 228, w: 620, h: 110, z: 2000 },
    ["RMSE Production", "R2 Production", "MAE Production"],
    "Qualité modèle"),
  cardVisual({ x: 660, y: 228, w: 596, h: 110, z: 2100 },
    ["Modèle Production", "Stage Production", "Stack OK"],
    "État du stack"),
  chartVisual("lineChart", { x: 24, y: 352, w: 1232, h: 344, z: 3000 },
    { entity: "um6p_gold_sample", col: "event_ts" },
    [{ entity: "um6p_gold_sample", col: "campus_load_kw" }],
    "Charge campus — 500 dernières heures (kW)")
]);

// ---- PAGE 2 : MLOps --------------------------------------------------------
writePage(pageIds.mlops, "MLOps", [
  titleBox({ x: 24, y: 16, w: 1000, h: 48 }, "Prévision & MLOps — LightGBM Campus"),
  cardVisual({ x: 24, y: 80, w: 1232, h: 116 },
    ["Runs MLflow", "Meilleur WAPE Entraînement", "Modèle Production", "Features Count"],
    "Suivi des entraînements MLflow"),
  chartVisual("clusteredBarChart", { x: 24, y: 208, w: 610, h: 488, z: 2000 },
    { entity: "um6p_model_comparison", col: "model" },
    [{ entity: "um6p_model_comparison", col: "WAPE_%" }],
    "Comparaison modèles — WAPE %"),
  tableVisual({ x: 650, y: 208, w: 606, h: 488, z: 2100 },
    "um6p_model_comparison", ["model", "WAPE_%", "RMSE", "MAE", "R2"],
    "Détail métriques par modèle")
]);

// ---- PAGE 3 : Drift --------------------------------------------------------
writePage(pageIds.drift, "Drift", [
  titleBox({ x: 24, y: 16, w: 1000, h: 48 }, "Drift & Qualité — PSI (Population Stability Index)"),
  cardVisual({ x: 24, y: 80, w: 1232, h: 116 },
    ["PSI Max Global", "Drift Statut Global", "Features Drift Significant"],
    "Synthèse drift"),
  chartVisual("barChart", { x: 24, y: 208, w: 610, h: 488, z: 2000 },
    { entity: "drift_features", col: "feature" },
    [{ entity: "drift_features", col: "psi" }],
    "PSI par feature monitorée"),
  tableVisual({ x: 650, y: 208, w: 606, h: 488, z: 2100 },
    "drift_features", ["feature", "psi", "status", "n_samples"],
    "Détail drift par feature")
]);

// ---- PAGE 4 : IoT ----------------------------------------------------------
writePage(pageIds.iot, "IoT", [
  titleBox({ x: 24, y: 16, w: 1000, h: 48 }, "Anomalies & IoT — Isolation Forest + Télémétrie"),
  cardVisual({ x: 24, y: 80, w: 1232, h: 116 },
    ["Anomalies Count", "Anomaly Rate Pct", "Mean Load Normal", "Mean Load Anomaly"],
    "Anomalies Isolation Forest"),
  chartVisual("lineChart", { x: 24, y: 208, w: 760, h: 488, z: 2000 },
    { entity: "um6p_gold_sample", col: "event_ts" },
    [{ entity: "um6p_gold_sample", col: "campus_load_kw" },
     { entity: "um6p_gold_sample", col: "rolling_mean_24h" }],
    "Charge & moyenne glissante 24h"),
  chartVisual("columnChart", { x: 800, y: 208, w: 456, h: 488, z: 2100 },
    { entity: "api_prometheus_metrics", col: "metric_name" },
    [{ entity: "api_prometheus_metrics", col: "value" }],
    "Observabilité API (Prometheus)")
]);

// ---------------------------------------------------------------------------
// 3. .pbip manifest
// ---------------------------------------------------------------------------
writeJson(path.join(OUT, "campus_energy.pbip"), {
  // Desktop enforces ^.../fabric/pbip/pbipProperties/1.[0-9]+.[0-9]+/schema.json$
  // (NOT fabric/item/pbip/definitionProperties) or it refuses the whole project.
  $schema: "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
  version: "1.0",
  artifacts: [{ report: { path: "campus_energy.Report" } }],
  settings: { enableAutoRecovery: true }
});

console.log("Native PBIP generated at:", OUT);
console.log("Visuals created:", vcount);

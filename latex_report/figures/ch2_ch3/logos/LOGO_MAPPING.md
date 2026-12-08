# Ch2/Ch3 tool table logo mapping

Updated: 2026-09-01

## New user logos (priority sources)

| Added file | Standard name | Tool |
|------------|---------------|------|
| `figures/ch2_ch3/nvidai_logo.png` | `logos/nvidia.png` | NVIDIA / Ollama |
| `figures/ch2_ch3/MLflow-logo.png` | `logos/mlflow.png` + `logos/mlflow.pdf` | MLflow |
| `figures/ch2_ch3/langgraphlogo.webp` | `logos/langgraph.png` + `logos/langgraph.pdf` | LangGraph |
| `figures/ch2_ch3/ollama-logo.png` | `logos/ollama.png` | (bundled with NVIDIA cell) |

## Full tool → logo mapping

### Chapitre 2

| Tool | LaTeX path | Source |
|------|------------|--------|
| Apache Kafka | `logos/kafka.png` | `assets/logos/dlogos/kafka.png` |
| MQTT / EMQX | `logos/mqtt.png` | `figures/ch2_ch3/mqtt.png` |
| Google Pub/Sub | `logos/pubsub.pdf` | `assets/logos/dlogos/pubsub.png` → PDF |
| PySpark | `logos/spark.png` | Wikimedia SVG (upgrade script) |
| Delta / Parquet | `logos/parquet.pdf` | `figures/pipelines/logos/parquet.pdf` |
| MinIO | `logos/minio.pdf` | MLflow repo SVG (upgrade script) |
| MLflow | `logos/mlflow.pdf` | **User** `MLflow-logo.png` |
| LightGBM | `logos/lightgbm.pdf` | LightGBM repo SVG (upgrade script) |
| XGBoost | `logos/xgboost.png` | Wikimedia (upgrade script) |
| scikit-learn | `logos/sklearn.png` | Wikimedia (upgrade script) |
| FastAPI | `logos/fastapi.png` | fastapi.tiangolo.com (upgrade script) |
| Docker | `logos/docker.png` | Wikimedia (upgrade script) |
| GitLab CI/CD | `logos/gitlab.png` | Wikimedia (upgrade script) |
| LangGraph | `logos/langgraph.pdf` | **User** `langgraphlogo.webp` |
| HuggingFace | `logos/huggingface.pdf` | huggingface.co SVG (upgrade script) |
| NVIDIA / Ollama | `logos/nvidia.png` | **User** `nvidai_logo.png` |

### Chapitre 3

| Tool | LaTeX path | Source |
|------|------------|--------|
| Power BI | `logos/powerbi.pdf` | `logo_powerbi.png` (repo root) → PDF |
| Grafana | `logos/grafana.png` | Wikimedia (upgrade script) |
| Prometheus | `logos/prometheus.png` | Wikimedia (upgrade script) |
| Command Center (React) | `logos/react.png` | Wikimedia React icon (upgrade script) |

## Presentation (`preamble/table_stack.tex`)

- Logo height: `0.78cm`, default max width: `2.0cm`, `keepaspectratio`
- Wide wordmarks: GitLab, LangGraph, NVIDIA → max width `1.55–1.6cm`
- Table stretch: `\stacktablesetup` → `\arraystretch{1.35}`

## Missing / weak logos

- **Parquet/Delta**: small pipeline PDF; Apache Parquet Wikimedia fetch failed (404)
- **Pub/Sub**: reuses GCP-style icon (same as cloud messaging family)

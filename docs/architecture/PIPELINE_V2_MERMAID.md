# Smart Campus Energy — Real-Time MLOps Digital Twin (UM6P Benguerir)

Mermaid (Eraser.io / Mermaid editor). Paste the fenced block below into Eraser Diagram-as-Code.

```mermaid
graph TD
  %% Smart Campus Energy — Real-Time MLOps Digital Twin (UM6P Benguerir)
  %% Eraser.io / Mermaid-compatible flowchart

  subgraph EDGE["1 · Edge & Ingestion Plane"]
    METERS["UM6P Campus IoT Smart Meters<br/>Voltage · P/Q · Current · Temp"]
    EMQX["EMQX Enterprise Broker<br/>MQTT high-frequency ingest"]
    ENTSOE["ENTSO-E Ingestion Worker<br/>entsoe_worker.py · A65 REST · tenacity"]
    KAFKA["Redpanda / Kafka Bus<br/>telemetry-raw · entsoe.actual_load.raw · anomalies-alerts"]
  end

  subgraph LAKE["2 · Medallion Lakehouse & Feature Store"]
    BRONZE["Bronze · Raw MQTT & ENTSO-E JSON/XML<br/>+ UTC audit metadata · MinIO Delta"]
    SILVER["Silver · Cleaned · Dedup · UTC-aligned TS<br/>PySpark / Delta Lake"]
    GOLD["Gold · Hourly peak · CO2 intensity<br/>Campus vs Grid load ratio"]
    FEAST_OFF["Feast Offline Store<br/>Delta Lake PIT features"]
    FEAST_ON["Feast Online Redis<br/>sub-10ms live features"]
    MAT["feast materialize-incremental<br/>post-Gold ETL sync"]
  end

  subgraph MLOPS["3 · Closed-Loop MLOps & Self-Healing"]
    LGBM["LightGBM · Load Forecasting"]
    IF["Isolation Forest · Anomaly Detection"]
    PSI["Evidently AI & PSI Engine<br/>feature / concept drift"]
    LOOP["drift_retrain_loop.py<br/>PSI &gt; 0.25 OR anomaly rate &gt; 15%"]
    SLACK["Slack Webhook Alerts"]
    GITLAB["GitLab CI Trigger API<br/>/api/v4/projects/:id/trigger/pipeline"]
    CANARY["Canary / Smart Router<br/>/api/v1/predict/smart-route"]
    SSE_CTRL["SSE status events<br/>graph nodes RED / GREEN"]
  end

  subgraph BRAIN["4 · Agentic AI & RAG · PFE Brain"]
    LG["LangGraph Multi-Agent Orchestrator<br/>Analytics · DevOps · Action"]
    NIM["NVIDIA NIM · build.nvidia.com"]
    NAPI["NVIDIA API Gateway<br/>integrate.api.nvidia.com/v1"]
    LLM["LLM inference · minimax-m3 · Nemotron 3 Ultra<br/>LLM_PROVIDER=nvidia"]
    OLLAMA["Ollama Local LLM Server<br/>:11434 · llama3.2 · LLM_PROVIDER=ollama"]
    VDB["Notion & Architecture KB<br/>Vector DB · ChromaDB / Qdrant"]
    FR["FlashRank Reranker<br/>ms-marco-MiniLM-L-12-v2"]
    BRAINAPI["PFE Brain API · :8091 · Chat SSE"]
    TOOLS["Agent Tools<br/>get_campus_realtime_load · get_entsoe_grid_status<br/>query_pfe_knowledge_base · trigger_retrain<br/>send_slack_alert · export_executive_audit"]
  end

  subgraph UX["5 · Command Center & Observability"]
    API["FastAPI Core · local :8000<br/>REST · WebSockets · SSE"]
    CC["UM6P Digital Twin Command Center<br/>React 3D · CommandCenter3DGraph.tsx<br/>2D/3D toggle · Power BI embeds"]
    AUDIT["Executive Audit Engine<br/>audit_generator.py · PDF · Notion publish"]
    PROM["Prometheus Exporter /metrics"]
    GRAF["Grafana<br/>p95/p99 · throughput · PSI · CO2"]
  end

  subgraph GCP["6 · GCP Cloud · pfe-smart-eng-achraf · europe-west1"]
    GCSR["GCS raw · smart-eng-raw-pfe-smart-eng-achraf"]
    GCSD["GCS delta · smart-eng-delta-pfe-smart-eng-achraf"]
    PS["Pub/Sub · raw_consumption · raw_weather"]
    CB["Cloud Build · CI container build"]
    AR["Artifact Registry · serve image"]
    CR["Cloud Run · smart-eng-api · prod HTTPS"]
  end

  %% Ingestion flows
  METERS --> EMQX --> KAFKA
  ENTSOE --> KAFKA
  KAFKA --> BRONZE --> SILVER --> GOLD

  %% Feature store
  GOLD --> FEAST_OFF
  GOLD --> MAT --> FEAST_ON
  FEAST_OFF --> LGBM
  FEAST_OFF --> IF
  FEAST_ON --> API

  %% Inference & closed loop
  LGBM --> CANARY
  IF --> CANARY
  CANARY --> API
  API --> PSI --> LOOP
  LOOP --> SLACK
  LOOP --> GITLAB
  LOOP --> SSE_CTRL
  GITLAB -.->|retrain| LGBM
  GITLAB -.->|retrain| IF

  %% GCP ingest & lake
  PS --> BRONZE
  GCSR --> BRONZE
  SILVER --> GCSD
  PS -.->|cloud streaming| GCSD

  %% Brain + LLM routing (Ollama local OR NVIDIA cloud)
  LG --> FR --> VDB
  LG --> TOOLS
  LG --> NAPI
  LG --> OLLAMA
  NIM --> NAPI
  LLM --> NAPI
  NAPI --> LG
  OLLAMA --> LG
  LG --> BRAINAPI
  TOOLS --> API
  TOOLS --> CR
  TOOLS --> LOOP
  TOOLS --> SLACK
  TOOLS --> AUDIT

  %% GCP deploy (GitLab CI)
  GITLAB -.->|CI/CD| CB
  CB --> AR
  GITLAB -.->|gcloud deploy| CR
  AR --> CR
  CANARY --> CR

  %% Presentation
  API --> CC
  CR -->|prod API| CC
  BRAINAPI -->|Chat UI · Graph-RAG| CC
  SSE_CTRL --> CC
  API --> AUDIT
  CR --> AUDIT
  API --> PROM --> GRAF
  CR --> PROM
  KAFKA -->|anomalies-alerts| IF
```

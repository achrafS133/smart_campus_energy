# Smart Campus IoT — Architecture Blueprint

## Système Intelligent et Plateforme IoT pour la Supervision et l'Optimisation Énergétique en Temps Réel d'un Smart Campus

---

## Table of Contents

1. [System Overview & Principles](#1-system-overview--principles)
2. [Comprehensive Medallion Architecture](#2-comprehensive-medallion-architecture)
3. [Cold/Hot Data Storage Strategy](#3-coldhot-data-storage-strategy)
4. [ML & Infrastructure Pipeline](#4-ml--infrastructure-pipeline)
5. [Actuator & API Control Logic](#5-actuator--api-control-logic)
6. [Infrastructure & Deployment](#6-infrastructure--deployment)
7. [Observability & Governance](#7-observability--governance)

---

## 1. System Overview & Principles

### 1.1 Functional Decomposition

| Layer | Function | Technology | Latency Target |
|-------|----------|------------|----------------|
| **READ** | Real-time sensor ingestion | MQTT v5 → Kafka Connect | < 500ms edge-to-broker |
| **PROCESS** | Stream enrichment + anomaly scoring | PySpark Structured Streaming + Delta Lake | < 2s bronze→silver |
| **PREDICT** | Load forecasting + occupancy inference | ONNX Runtime + MLflow deployed models | < 100ms inference |
| **WRITE** | HVAC/Lighting control commands | MQTT QoS 1 + REST API with idempotency | < 1s command delivery |
| **OBSERVE** | Drift detection + pipeline health | Prometheus + Grafana + Evidently AI | 15s scrape interval |

### 1.2 Design Principles

- **Idempotent Actuation**: Every control command carries a command_id + checksum; actuators deduplicate before execution.
- **Separation of Storage Tiers**: Hot path (Redis + Delta Lake cached) for sub-second reads; Cold path (Parquet on ADLSgen2/MinIO) for analytical workloads.
- **Zero-Trust Sensor Data**: All MQTT payloads are signed (HMAC-SHA256) at the edge gateway; verified before Kafka admission.
- **Fail-Safe Defaults**: If the prediction service is unreachable, actuators revert to scheduled baseline profiles (no off-state ambiguity).
- **Modular MLOps**: Each model is a versioned, containerized artifact tracked in MLflow Model Registry with stage gates (None→Staging→Production→Archived).

---

## 2. Comprehensive Medallion Architecture

### 2.1 End-to-End Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              EDGE / CAMPUS LAYER                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────────────────┐    │
│  │ Energy    │  │ Temp/    │  │ CO2/     │  │ CV Occupancy                │    │
│  │ Meters   │  │ Humidity │  │ VOC Snsr │  │ (RTSP→YOLOv8→MQTT publish)  │    │
│  │ (Modbus) │  │ (BACnet) │  │ (BACnet) │  │ Jetson Nano / RPi5          │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────────┬───────────────────┘    │
│       │              │              │                    │                        │
│  ┌────▼──────────────▼──────────────▼────────────────────▼─────┐                │
│  │              Edge Gateway (Mosquitto + EdgeX Foundry)       │                │
│  │   • Protocol translation (Modbus/BACnet → MQTT v5)         │                │
│  │   • HMAC-SHA256 payload signing with per-device shared key  │                │
│  │   • Local buffering (SQLite WAL) during connectivity loss   │                │
│  │   • Store-and-forward with exactly-once Kafka delivery     │                │
│  └─────────────────────────┬───────────────────────────────────┘                │
└────────────────────────────┼────────────────────────────────────────────────────┘
                             │ MQTT v5 (TLS 1.3)
                             ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           INGESTION LAYER                                       │
│  ┌──────────────────────────────────────────────────────────────────────────┐  │
│  │  EMQX 5.x Cluster (3-node HA)                                           │  │
│  │  • Topic structure: campus/{building}/{floor}/{room}/{sensor_type}       │  │
│  │  • Rule Engine → Kafka Sink Connector (exactly-once via txid)           │  │
│  │  • Payload validation (JSON Schema Registry - Confluent)                │  │
│  └────────────────────────────┬─────────────────────────────────────────────┘  │
│                               │                                                │
│  ┌────────────────────────────▼─────────────────────────────────────────────┐  │
│  │  Apache Kafka 3.x (KRaft mode, 5 brokers, 3 controllers)                │  │
│  │  Topics:                                                                  │  │
│  │    • campus.sensors.raw          (partition by building_id, 24 parts)    │  │
│  │    • campus.occupancy.raw        (partition by camera_id, 12 parts)     │  │
│  │    • campus.commands.output      (partition by actuator_id, 12 parts)   │  │
│  │    • campus.model.predictions    (compact topic, 6 parts)               │  │
│  │  Retention: 72h hot, then tiered to S3/ADLS via Kafka Tiered Storage    │  │
│  └────────────────────────────┬─────────────────────────────────────────────┘  │
└───────────────────────────────┼────────────────────────────────────────────────┘
                                │
┌───────────────────────────────▼────────────────────────────────────────────────┐
│                        PROCESSING LAYER (Medallion)                             │
│                                                                                │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  ★ BRONZE LAYER — Raw Ingestion (Append-Only Delta Tables)             │   │
│  │                                                                         │   │
│  │  Engine: PySpark Structured Streaming (3 executors, 8 cores each)      │   │
│  │  Source: Kafka (readStream, startingOffsets=earliest)                   │   │
│  │  Operations:                                                           │   │
│  │    • Deserialize Avro/JSON → Spark StructType                           │   │
│  │    • Add metadata: ingestion_ts, kafka_offset, kafka_partition          │   │
│  │    • Verify HMAC signature (UDF calling edge_shared_key lookup)        │   │
│  │    • Write to Delta Lake: delta-s3://bronze/sensors_raw/               │   │
│  │    • Write to Delta Lake: delta-s3://bronze/occupancy_raw/             │   │
│  │  Checkpoint: s3://checkpoints/bronze/sensors/                          │   │
│  │  Trigger: processingTime='10 seconds'                                  │   │
│  │  Schema: see config/schemas/bronze_sensor_schema.json                  │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                │                                              │
│  ┌─────────────────────────────▼───────────────────────────────────────────┐   │
│  │  ★ SILVER LAYER — Cleaned, Deduplicated, Enriched                      │   │
│  │                                                                         │   │
│  │  Engine: PySpark Structured Streaming + Delta Lake MERGE               │   │
│  │  Operations:                                                           │   │
│  │    • Drop failed HMAC records → quarantine table (bronze.quarantine)   │   │
│  │    • Deduplicate by (device_id, event_ts) using watermark 5 min        │   │
│  │    • Normalize units: kWh, °C, ppm → standard SI                       │   │
│  │    • Join with dimension tables:                                       │   │
│  │       - dim_building (metadata: surface_area, orientation, HVAC_model) │   │
│  │       - dim_room (metadata: capacity, zone_type, lighting_fixture_id)  │   │
│  │       - dim_device (metadata: calibration_date, firmware_version)      │   │
│  │    • Compute derived features:                                         │   │
│  │       - energy_per_m2 = kwh / room_surface_area                       │   │
│  │       - occupancy_density = person_count / room_capacity               │   │
│  │       - thermal_delta = room_temp - outdoor_temp                       │   │
│  │    • Write to Delta Lake: delta-s3://silver/sensors_enriched/          │   │
│  │    • Write to Delta Lake: delta-s3://silver/occupancy_enriched/        │   │
│  │  Trigger: processingTime='30 seconds'                                  │   │
│  │  Watermark: event_ts + 5 minutes                                       │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                │                                              │
│  ┌─────────────────────────────▼───────────────────────────────────────────┐   │
│  │  ★ GOLD LAYER — Aggregated Business Metrics + Feature Store            │   │
│  │                                                                         │   │
│  │  Engine: PySpark Batch (hourly) + Structured Streaming (real-time)     │   │
│  │                                                                         │   │
│  │  ┌─ STREAMING GOLD (Tumbling Windows) ──────────────────────────────┐   │   │
│  │  │  • 1-min tumbling: avg_power, max_temp, occupancy_count         │   │   │
│  │  │  • 5-min tumbling: rolling Z-score for anomaly scoring          │   │   │
│  │  │  • 15-min tumbling: feature vectors pushed to Feast Feature     │   │   │
│  │  │    Store (online server = Redis, offline = Delta Lake)          │   │   │
│  │  │  Write: delta-s3://gold/realtime_metrics/                       │   │   │
│  │  └──────────────────────────────────────────────────────────────────┘   │   │
│  │                                                                         │   │
│  │  ┌─ BATCH GOLD (Hourly/Daily) ──────────────────────────────────────┐   │   │
│  │  │  • Hourly: kWh_consumed, peak_demand, occupancy_hours           │   │   │
│  │  │  • Daily: energy_use_intensity (EUI), anomaly_rate,              │   │   │
│  │  │    baseline_deviation_pct                                        │   │   │
│  │  │  • Weekly: model_drift_score, sensor_availability_pct           │   │   │
│  │  │  Write: delta-s3://gold/analytics_daily/                        │   │   │
│  │  │  Write: delta-s3://gold/analytics_hourly/                       │   │   │
│  │  └──────────────────────────────────────────────────────────────────┘   │   │
│  │                                                                         │   │
│  │  ┌─ FEATURE STORE (Feast) ──────────────────────────────────────────┐   │   │
│  │  │  Online: Redis Cluster (6 nodes, 128GB) — sub-ms feature reads   │   │   │
│  │  │  Offline: Delta Lake gold.realtime_metrics — training datasets   │   │   │
│  │  │  Features:                                                        │   │   │
│  │  │    - campus_hourly_power_24h: [kwh_t-1..kwh_t-24]               │   │   │
│  │  │    - campus_occupancy_4h: [occ_t-1..occ_t-4]                    │   │   │
│  │  │    - campus_weather: [temp_out, humidity, solar_irradiance]      │   │   │
│  │  │    - campus_temporal: [hour_sin, hour_cos, day_of_week]         │   │   │
│  │  └──────────────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Kafka Topic Design

| Topic | Partitions | Replication | Retention | Cleanup | Key | Value Format |
|-------|-----------|-------------|-----------|---------|-----|-------------|
| `campus.sensors.raw` | 24 | 3 | 72h | delete | `building_id` | Avro (Schema Registry) |
| `campus.occupancy.raw` | 12 | 3 | 72h | delete | `camera_id` | Avro |
| `campus.sensors.quarantine` | 6 | 3 | 168h | delete | `device_id` | JSON |
| `campus.model.predictions` | 6 | 3 | 168h | compact | `room_id` | Avro |
| `campus.commands.output` | 12 | 3 | 168h | compact | `actuator_id` | Avro |
| `campus.commands.ack` | 6 | 3 | 72h | delete | `actuator_id` | Avro |

### 2.3 Delta Lake Table Registry

```
delta-s3://
├── bronze/
│   ├── sensors_raw/          # append-only, 7-day retention, VACUUM after 24h
│   ├── occupancy_raw/        # append-only, 7-day retention
│   └── quarantine/           # failed HMAC / schema validation
├── silver/
│   ├── sensors_enriched/     # MERGE upsert by (device_id, event_ts)
│   ├── occupancy_enriched/   # MERGE upsert by (camera_id, window_ts)
│   └── dim/
│       ├── dim_building/
│       ├── dim_room/
│       └── dim_device/
├── gold/
│   ├── realtime_metrics/     # 1-min / 5-min / 15-min aggregates
│   ├── analytics_hourly/     # hourly aggregates + model predictions
│   ├── analytics_daily/      # daily KPIs + drift metrics
│   └── feature_store/        # offline training feature snapshots
└── ml/
    ├── training_datasets/    # versioned via DVC
    ├── model_artifacts/      # serialized ONNX models
    └── drift_reports/        # Evidently AI HTML reports
```

---

## 3. Cold/Hot Data Storage Strategy

### 3.1 Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        STORAGE ARCHITECTURE                             │
│                                                                          │
│  ┌──────────────── HOT PATH (< 100ms) ────────────────────┐            │
│  │                                                          │            │
│  │  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐ │            │
│  │  │ Redis Cluster│  │ Delta Cache  │  │ Kafka Page     │ │            │
│  │  │ (Feature     │  │ (Data        │  │ Cache (Tiered  │ │            │
│  │  │  Store Online│  │  Skipping    │  │  Storage:      │ │            │
│  │  │  + Latest    │  │  Z-Order by  │  │  recent=local, │ │            │
│  │  │  Commands)   │  │  building_id │  │  old=S3)       │ │            │
│  │  │              │  │  + Compaction│  │                │ │            │
│  │  │ TTL: 24h     │  │  every 1h    │  │ Retain: 72h    │ │            │
│  │  └─────────────┘  └──────────────┘  └────────────────┘ │            │
│  │                                                          │            │
│  │  Use for: Real-time dashboard, control loop reads,      │            │
│  │           model inference feature fetch, command state   │            │
│  └──────────────────────────────────────────────────────────┘            │
│                                                                          │
│  ┌──────────────── WARM PATH (< 5s) ─────────────────────┐             │
│  │                                                          │             │
│  │  ┌──────────────────────────────────────────────────┐   │             │
│  │  │ Delta Lake (Silver + Gold) on MinIO/S3           │   │             │
│  │  │ • OPTIMIZE + Z-ORDER every 2 hours               │   │             │
│  │  │ • Data Skipping statistics enabled                │   │             │
│  │  │ • CDF (Change Data Feed) enabled for incremental  │   │             │
│  │  │   reads by downstream consumers                   │   │             │
│  │  │ • Retention: 90 days                              │   │             │
│  │  └──────────────────────────────────────────────────┘   │             │
│  │                                                          │             │
│  │  Use for: Dashboard drill-downs, ad-hoc analytics,      │             │
│  │           model retraining dataset construction          │             │
│  └──────────────────────────────────────────────────────────┘             │
│                                                                          │
│  ┌──────────────── COLD PATH (< 30s) ────────────────────┐             │
│  │                                                          │             │
│  │  ┌──────────────────────────────────────────────────┐   │             │
│  │  │ Parquet on ADLSgen2 / MinIO (Lifecycle Policy)   │   │             │
│  │  │ • Converted from Delta VACUUMED segments          │   │             │
│  │  │ • Snappy compression, partitioned by              │   │             │
│  │  │   building_id/year/month/day                      │   │             │
│  │  │ • Accessed via external table in Trino/Presto     │   │             │
│  │  │ Retention: 7 years (regulatory compliance)        │   │             │
│  │  └──────────────────────────────────────────────────┘   │             │
│  │                                                          │             │
│  │  Use for: Historical trend analysis, regulatory audit,   │             │
│  │           annual energy reporting, long-term model retrain│             │
│  └──────────────────────────────────────────────────────────┘             │
│                                                                          │
│  ┌──────────────── ARCHIVE PATH (< 5min) ────────────────┐             │
│  │                                                          │             │
│  │  ┌──────────────────────────────────────────────────┐   │             │
│  │  │ Azure Blob Archive / Glacier equivalent           │   │             │
│  │  │ • Gzip-compressed Parquet bundles                  │   │             │
│  │  │ • Partitioned by year only                         │   │             │
│  │  │ • Minimum storage duration: 180 days               │   │             │
│  │  │ • Rehydration: prio=Standard (5h), Bulk (12h)     │   │             │
│  │  └──────────────────────────────────────────────────┘   │             │
│  │                                                          │             │
│  │  Use for: Disaster recovery, legal hold, 10-year audit   │             │
│  └──────────────────────────────────────────────────────────┘             │
└──────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Data Lifecycle Policy

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│ Kafka Topic │────▶│ Delta Bronze│────▶│ Delta Silver│────▶│ Delta Gold   │
│ Retain: 72h │     │ Retain: 7d  │     │ Retain: 90d │     │ Retain: 90d  │
│ VACUUM: 24h │     │ VACUUM: 48h │     │ VACUUM: 7d  │     │ VACUUM: 7d   │
└─────────────┘     └──────┬──────┘     └──────┬──────┘     └──────┬───────┘
                           │                    │                    │
                    After 7d ────────▶  After 90d ────────▶  After 90d
                    Convert to            Convert to            Convert to
                    Parquet (Warm)        Parquet (Cold)        Parquet + Archive
                    via OPTIMIZE          via VACUUM +          via Lifecycle
                    + Z-ORDER             Copy to cold          Policy (S3)
                                          bucket
```

### 3.3 Query Routing Matrix

| Consumer | Access Pattern | Storage Target | Max Latency | Tool |
|----------|---------------|---------------|-------------|------|
| Control Loop | Latest sensor value per room | Redis HASH `room:{id}:latest` | 5ms | Redis GET |
| ML Inference | 24h power history + 4h occupancy | Feast Online (Redis) | 10ms | Feast get_online_features |
| Dashboard (real-time) | 1-min aggregates last 2h | Delta Gold (Data Skipping) | 500ms | Spark SQL |
| Dashboard (historical) | Hourly/daily aggregates | Delta Gold + Trino | 3s | Trino SQL |
| Model Training | 1+ year history | Delta Silver + Cold Parquet | 30s | Spark Batch |
| Compliance Audit | Raw sensor data 7yr | Cold Parquet + Archive | 5min | Trino + S3 Select |

### 3.4 Delta Lake Optimization Schedule

| Operation | Frequency | Tables | Command |
|-----------|-----------|--------|---------|
| `OPTIMIZE` | Every 2h | Silver, Gold | `OPTIMIZE delta.`/silver/sensors_enriched` ZORDER BY (building_id, room_id)` |
| `VACUUM` | Daily at 02:00 UTC | Bronze (48h retention) | `VACUUM delta.`/bronze/sensors_raw` RETAIN 48 HOURS` |
| `VACUUM` | Weekly Sun 03:00 UTC | Silver, Gold (168h) | `VACUUM delta.`/silver/sensors_enriched` RETAIN 168 HOURS` |
| `CONVERT TO PARQUET` | Daily at 03:00 UTC | Bronze > 7d | Spark ETL → Cold bucket |
| `DESCRIBE HISTORY` | Hourly | All | Monitoring: check last commit timestamp |
| `CDF READ` | On-demand | Silver | `spark.read.format("delta").option("readChangeDataFeed", "true")` |

---

## 4. ML & Infrastructure Pipeline

### 4.1 Modular Directory Structure

```
smart-campus-iot/
├── src/
│   ├── ingestion/                    # READ Layer
│   │   ├── __init__.py
│   │   ├── mqtt_consumer.py          # EMQX → Kafka bridge config + health
│   │   ├── schema_registry.py        # Avro schema registration + evolution
│   │   ├── edge_gateway_sim.py       # Simulated sensor publisher (dev/test)
│   │   └── hmac_validator.py         # Payload integrity verification UDF
│   │
│   ├── processing/                   # PROCESS Layer (Medallion ETL)
│   │   ├── __init__.py
│   │   ├── bronze_writer.py          # Kafka → Delta Bronze stream job
│   │   ├── silver_enricher.py        # Bronze → Silver stream job + MERGE
│   │   ├── gold_aggregator.py        # Silver → Gold batch + stream jobs
│   │   ├── feature_publisher.py      # Gold → Feast Feature Store push
│   │   ├── dimension_loader.py       # Slowly-changing dim type-2 loader
│   │   └── quarantine_handler.py     # Failed records → quarantine topic
│   │
│   ├── ml/                           # PREDICT Layer
│   │   ├── __init__.py
│   │   ├── pipeline/
│   │   │   ├── __init__.py
│   │   │   ├── feature_engineering.py    # Feature computation from Feast
│   │   │   ├── dataset_builder.py        # Train/val/test split with time-series split
│   │   │   ├── trainer.py                # Orchestrate training runs
│   │   │   ├── evaluator.py              # Metrics: MAE, WAPE, F1, AUROC
│   │   │   └── registrar.py              # MLflow model registration + stage transition
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── anomaly_detector.py       # Isolation Forest + Autoencoder
│   │   │   ├── load_forecaster.py        # TFT / PatchTST for energy forecasting
│   │   │   ├── occupancy_predictor.py     # LSTM + attention for occupancy
│   │   │   └── ensemble_router.py        # Model selection by regime (occupied/unoccupied)
│   │   │
│   │   ├── serving/
│   │   │   ├── __init__.py
│   │   │   ├── inference_server.py       # FastAPI + ONNX Runtime
│   │   │   ├── batch_scorer.py           # Spark UDF batch scoring
│   │   │   └── model_watcher.py          # Poll MLflow for stage→Production transitions
│   │   │
│   │   ├── monitoring/
│   │   │   ├── __init__.py
│   │   │   ├── drift_detector.py         # Evidently AI + Kolmogorov-Smirnov
│   │   │   ├── performance_tracker.py    # Prediction vs actual metrics
│   │   │   └── alert_manager.py          # Slack/PagerDuty alerting
│   │   │
│   │   └── config/
│   │       ├── training_config.yaml      # Hyperparameters, splits, targets
│   │       ├── serving_config.yaml       # ONNX batch size, timeout, model URI
│   │       └── drift_config.yaml         # Thresholds, reference datasets
│   │
│   ├── actuator/                     # WRITE Layer
│   │   ├── __init__.py
│   │   ├── command_builder.py        # Build idempotent control commands
│   │   ├── debounce_engine.py        # Rate-limit + cooldown enforcement
│   │   ├── safety_validator.py       # Pre-execution safety checks
│   │   ├── state_manager.py          # Redis-backed actuator state tracker
│   │   ├── feedback_collector.py     # Command ACK → Kafka → model feedback
│   │   └── schedule_fallback.py      # Baseline schedule when ML is offline
│   │
│   ├── api/                          # REST Interface
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI application entry
│   │   ├── routes/
│   │   │   ├── sensors.py            # GET /sensors/{room_id}/latest
│   │   │   ├── predictions.py        # GET /predictions/{room_id}
│   │   │   ├── commands.py           # POST /commands/{actuator_id}
│   │   │   └── overrides.py          # POST /overrides (manual override)
│   │   ├── middleware/
│   │   │   ├── auth.py               # JWT validation (Entra ID)
│   │   │   └── rate_limiter.py       # Token bucket per client
│   │   └── schemas/
│   │       ├── command_schema.py      # Pydantic models for commands
│   │       └── response_schema.py     # Pydantic models for responses
│   │
│   ├── cv/                           # Computer Vision Module
│   │   ├── __init__.py
│   │   ├── detector.py               # YOLOv8-nano person detection
│   │   ├── tracker.py                # ByteTrack multi-object tracker
│   │   ├── rtsp_consumer.py          # RTSP stream reader + frame extraction
│   │   └── occupancy_publisher.py    # Count → MQTT publish
│   │
│   └── monitoring/                   # Cross-cutting Observability
│       ├── __init__.py
│       ├── metrics_exporter.py       # Prometheus counter/gauge/histogram
│       ├── health_checker.py         # Liveness/readiness probes
│       └── log_configurator.py       # Structured JSON logging (structlog)
│
├── config/
│   ├── kafka/
│   │   ├── topics.yaml               # Topic definitions + replication
│   │   └── connectors/               # Kafka Connect sink/source configs
│   │       ├── mqtt-source.json
│   │       └── delta-lake-sink.json
│   ├── delta/
│   │   ├── bronze_schemas/           # JSON schema per Bronze table
│   │   │   ├── sensor_raw.json
│   │   │   └── occupancy_raw.json
│   │   └── optimization_schedule.yaml
│   ├── feast/
│   │   ├── feature_repo/
│   │   │   ├── feature_definitions.py
│   │   │   ├── entity_definitions.py
│   │   │   └── feature_store.yaml
│   │   └── online_serving_config.yaml
│   ├── mlflow/
│   │   ├── tracking_server.yaml
│   │   └── model_registry_policy.yaml
│   └── redis/
│       └── room_state_schema.json
│
├── infra/
│   ├── docker/
│   │   ├── docker-compose.yml        # Full stack local dev
│   │   ├── Dockerfile.ingestion
│   │   ├── Dockerfile.processor
│   │   ├── Dockerfile.ml-serving
│   │   ├── Dockerfile.actuator
│   │   └── Dockerfile.cv-edge
│   └── terraform/
│       ├── main.tf                   # Cloud infra (Kafka, S3, Redis, MLflow)
│       ├── variables.tf
│       └── outputs.tf
│
├── pipelines/                        # CI/CD Pipeline Definitions
│   ├── ci.yml                        # Lint, test, schema validation
│   ├── cd-ml.yml                     # ML model deployment pipeline
│   └── cd-app.yml                    # Application deployment pipeline
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── conftest.py
│
├── dvc.yaml                          # DVC pipeline for data versioning
├── params.yaml                       # DVC parameters
├── pyproject.toml                    # Python project config (ruff, pytest, mypy)
├── Makefile                          # Common dev commands
└── .env.example                      # Environment template
```

### 4.2 ML Algorithm Selection & Rationale

#### 4.2.1 Anomaly Detection (Real-Time)

| Algorithm | Use Case | Latency | Rationale |
|-----------|----------|---------|-----------|
| **Isolation Forest** | Univariate point anomalies (energy spikes) | < 1ms | No distribution assumption; O(n log n) training; ONNX-exportable; handles concept drift via periodic retrain |
| **LSTM Autoencoder** | Multivariate contextual anomalies (temp+occupancy+power) | < 5ms | Learns temporal patterns; reconstruction error = anomaly score; captures inter-sensor correlations |
| **STL + IQR** | Seasonal trend decomposition for baseline deviation | < 1ms | Lightweight; no ML training; effective for daily/weekly seasonality; used as fast pre-filter before ML model |

**Production Strategy**: Three-tier cascade:
1. STL+IQR fast filter (catches 60% obvious anomalies in < 1ms)
2. Isolation Forest per-room model (catches 30% univariate anomalies in < 1ms)
3. LSTM Autoencoder building-level model (catches remaining 10% complex anomalies in < 5ms)

#### 4.2.2 Load Forecasting (15-min to 24-hr horizon)

| Algorithm | Horizon | MAPE (Expected) | Rationale |
|-----------|---------|-----------------|-----------|
| **Temporal Fusion Transformer (TFT)** | 15min–6hr | 3–5% | SOTA for multi-horizon; interpretable attention weights; handles static + time-varying covariates; quantile output for uncertainty |
| **PatchTST** | 6hr–24hr | 4–6% | Channel-independent; patching reduces complexity; superior long-horizon; ONNX-exportable |
| **Prophet (fallback)** | 24hr+ | 8–12% | Robust to missing data; fast inference; used when TFT confidence < threshold |

**Production Strategy**: Ensemble router selects model by:
- Horizon ≤ 6h → TFT
- Horizon 6–24h → PatchTST
- TFT prediction interval width > 20% of mean → fallback to Prophet
- All models output prediction + 95% CI; control logic uses lower bound for energy-saving commands

#### 4.2.3 Occupancy Prediction

| Algorithm | Use Case | Rationale |
|-----------|----------|-----------|
| **LSTM + Temporal Attention** | Next-15min occupancy count | Captures periodic patterns + short-term dynamics; attention highlights relevant timesteps |
| **XGBoost (baseline)** | Hourly occupancy classification (0/low/high) | Tabular features (hour, day, academic calendar); fast; interpretable via SHAP |

### 4.3 MLflow Model Lifecycle

```
┌──────────────┐    ┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  Experiment   │    │   Staging     │    │  Production   │    │  Archived     │
│  (Training)   │───▶│  (Shadow Test)│───▶│  (Live Serve) │───▶│  (Rollback)   │
│               │    │               │    │               │    │               │
│ • Log params  │    │ • A/B vs prod │    │ • ONNX export │    │ • Kept 90d    │
│ • Log metrics │    │ • 20% traffic │    │ • Deploy K8s  │    │ • Audit trail │
│ • DVC data ver│    │ • 7 day eval  │    │ • 100% traffic│    │               │
│ • Auto tag    │    │ • Rollback OK │    │ • Drift watch │    │               │
└──────────────┘    └───────────────┘    └───────────────┘    └───────────────┘
       │                    │                     │                     │
   MLflow Run          MLflow Model          MLflow Model          MLflow Model
   status: ACTIVE      stage: Staging        stage: Production     stage: Archived
```

**Stage Transition Gates**:
- `None → Staging`: WAPE < 8% on holdout + no regression on anomaly F1
- `Staging → Production`: Shadow mode WAPE within 2% of current production + latency < 50ms p99
- `Production → Archived`: Replaced by new model OR drift score > threshold for 3 consecutive days

### 4.4 DVC Data Versioning Pipeline

```yaml
# dvc.yaml
stages:
  extract_training_data:
    cmd: python -m src.ml.pipeline.dataset_builder --config config/ml/training_config.yaml
    deps:
      - src/ml/pipeline/dataset_builder.py
      - config/ml/training_config.yaml
    params:
      - extract.start_date
      - extract.end_date
      - extract.target_rooms
    outs:
      - data/processed/training_dataset.parquet
    meta:
      description: "Extract + version training data from Delta Silver/Gold"

  train_anomaly_detector:
    cmd: python -m src.ml.pipeline.trainer --model anomaly_detector --config config/ml/training_config.yaml
    deps:
      - src/ml/models/anomaly_detector.py
      - data/processed/training_dataset.parquet
    params:
      - train.anomaly.n_estimators
      - train.anomaly.contamination
    outs:
      - models/anomaly_detector.onnx
    metrics:
      - metrics/anomaly_metrics.json:
          cache: false

  train_load_forecaster:
    cmd: python -m src.ml.pipeline.trainer --model load_forecaster --config config/ml/training_config.yaml
    deps:
      - src/ml/models/load_forecaster.py
      - data/processed/training_dataset.parquet
    params:
      - train.forecast.hidden_size
      - train.forecast.num_heads
      - train.forecast.learning_rate
      - train.forecast.epochs
    outs:
      - models/load_forecaster.onnx
    metrics:
      - metrics/forecast_metrics.json:
          cache: false

  evaluate_and_register:
    cmd: python -m src.ml.pipeline.registrar --config config/ml/training_config.yaml
    deps:
      - models/anomaly_detector.onnx
      - models/load_forecaster.onnx
      - metrics/anomaly_metrics.json
      - metrics/forecast_metrics.json
    metrics:
      - metrics/registration_status.json:
          cache: false
```

---

## 5. Actuator & API Control Logic

### 5.1 Control Loop Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        CLOSED-LOOP CONTROL SYSTEM                         │
│                                                                            │
│  ┌──────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────┐ │
│  │  Sensor   │────▶│  Prediction  │────▶│  Decision    │────▶│ Actuator │ │
│  │  Reading  │     │  Engine      │     │  Engine      │     │ Command  │ │
│  │           │     │              │     │              │     │          │ │
│  │ Kafka:    │     │ ONNX RT:     │     │ Rules +      │     │ MQTT:    │ │
│  │ silver.   │     │ TFT → 15min  │     │ Debounce +   │     │ QoS 1    │ │
│  │ sensors_  │     │ load forecast│     │ Safety +     │     │ Retain:  │ │
│  │ enriched  │     │              │     │ Hysteresis   │     │ Last     │ │
│  │           │     │ IF → anomaly │     │              │     │          │ │
│  │ Redis:    │     │ score        │     │ Input:       │     │ Topic:   │ │
│  │ room:latest│    │              │     │  • forecast  │     │ campus/  │ │
│  └──────────┘     └──────────────┘     │  • occupancy │     │ commands/│ │
│       ▲                                │  • current   │     │ {act_id} │ │
│       │                                │  • last_cmd  │     │          │ │
│       │         ┌──────────────┐       │  • constraints│    └────┬─────┘ │
│       │         │  Feedback    │       │              │          │       │
│       │         │  Collector   │◀──────┤ Output:      │          │       │
│       │         │              │       │  • command   │          │       │
│       │         │  Kafka:      │       │  • target    │          │       │
│       │         │  commands.   │       │  • value     │          │       │
│       │         │  ack         │       │  • confidence│          │       │
│       │         └──────────────┘       └──────────────┘          │       │
│       │                                                             │       │
│       └─────────────────────────────────────────────────────────────┘       │
│                          (ACK confirms execution)                           │
└────────────────────────────────────────────────────────────────────────────┘
```

### 5.2 Anti-Toggle Safety Mechanisms (Critical)

#### 5.2.1 Hysteresis Band Controller

Prevents oscillation when the measured value hovers near a threshold:

```python
class HysteresisBandController:
    def __init__(self, upper_threshold, lower_threshold, current_state):
        self.upper = upper_threshold
        self.lower = lower_threshold
        self.state = current_state

    def evaluate(self, value):
        if self.state == "OFF" and value >= self.upper:
            self.state = "ON"
        elif self.state == "ON" and value <= self.lower:
            self.state = "OFF"
        return self.state
```

**Campus Example**:
- HVAC cooling: ON when predicted_temp > 26°C, OFF when predicted_temp < 23°C (3°C hysteresis band)
- Lighting: ON when occupancy > 0, OFF when occupancy = 0 for > 10 minutes (time-delay hysteresis)
- Dimming: Level increases when occupancy_density > 0.5, decreases when < 0.3 (20% band)

#### 5.2.2 Debounce Engine (Rate Limiting)

```python
class DebounceEngine:
    MIN_COMMAND_INTERVAL = {
        "hvac_setpoint": timedelta(minutes=15),
        "light_on_off": timedelta(minutes=5),
        "light_dimming": timedelta(minutes=2),
    }

    MAX_DAILY_TRANSITIONS = {
        "hvac_setpoint": 24,
        "light_on_off": 12,
        "light_dimming": 60,
    }

    def should_allow(self, actuator_id: str, command_type: str, redis: Redis) -> tuple[bool, str]:
        key_interval = f"debounce:{actuator_id}:{command_type}"
        key_daily = f"daily_count:{actuator_id}:{command_type}:{date.today()}"

        last_command_ts = redis.get(key_interval)
        if last_command_ts:
            elapsed = now() - parse(last_command_ts)
            if elapsed < self.MIN_COMMAND_INTERVAL[command_type]:
                return False, f"Cooldown: {self.MIN_COMMAND_INTERVAL[command_type] - elapsed} remaining"

        daily_count = int(redis.get(key_daily) or 0)
        if daily_count >= self.MAX_DAILY_TRANSITIONS[command_type]:
            return False, f"Daily limit reached: {daily_count}/{self.MAX_DAILY_TRANSITIONS[command_type]}"

        return True, "OK"
```

#### 5.2.3 Command Idempotency Protocol

Every control command follows this schema to prevent duplicate execution:

```json
{
  "command_id": "uuid4",
  "actuator_id": "hvac-bldA-floor2-room205",
  "command_type": "hvac_setpoint",
  "value": 22.5,
  "unit": "celsius",
  "confidence": 0.87,
  "source": "ml_prediction",
  "model_version": "tft:v12",
  "timestamp": "2026-06-09T14:00:00Z",
  "ttl_seconds": 300,
  "checksum": "hmac-sha256-of-above-fields"
}
```

**Actuator-side deduplication**:
1. Actuator maintains LRU cache of last 100 command_ids (Redis SET on gateway)
2. If command_id is in cache → ACK with status=DUPLICATE (no execution)
3. If command_id is new → Execute → Store in cache → ACK with status=EXECUTED
4. If TTL expired → ACK with status=EXPIRED (no execution)

#### 5.2.4 Safety Validator (Pre-Execution Checks)

```python
class SafetyValidator:
    HARD_LIMITS = {
        "hvac_setpoint": {"min": 16.0, "max": 30.0},
        "light_dimming_pct": {"min": 10, "max": 100},
        "light_on_off": {"allowed_values": [0, 1]},
    }

    OVERRIDE_SOURCES = {"manual_override", "emergency_shutdown", "fire_alarm"}
    OVERRIDE_TTL = timedelta(hours=2)

    def validate(self, command: Command, redis: Redis) -> ValidationResult:
        # 1. Check hard limits
        limits = self.HARD_LIMITS[command.command_type]
        if command.value < limits["min"] or command.value > limits["max"]:
            return ValidationResult(reject=True, reason="HARD_LIMIT_VIOLATION")

        # 2. Check active override
        override_key = f"override:{command.actuator_id}"
        if redis.exists(override_key):
            override = redis.get(override_key)
            return ValidationResult(reject=True, reason=f"ACTIVE_OVERRIDE: {override['source']}")

        # 3. Check emergency state
        if redis.sismember("emergency:buildings", command.building_id):
            return ValidationResult(reject=True, reason="EMERGENCY_LOCKOUT")

        # 4. Check model confidence
        if command.confidence < 0.6:
            return ValidationResult(reject=True, reason="LOW_CONFIDENCE")

        # 5. Check delta from current state (prevent large jumps)
        current = self._get_current_state(command.actuator_id, redis)
        delta = abs(command.value - current)
        max_delta = self.MAX_DELTA[command.command_type]
        if delta > max_delta:
            return ValidationResult(
                reject=True,
                reason=f"DELTA_TOO_LARGE: {delta} > {max_delta}. Suggested: ramp in steps."
            )

        return ValidationResult(reject=False, reason="OK")
```

#### 5.2.5 Complete Control Flow Sequence

```
1. Prediction Engine produces forecast (every 15 min)
   └─▶ Publish to Kafka: campus.model.predictions

2. Decision Engine consumes prediction
   ├─▶ Fetch current state from Redis: room:{id}:actuators
   ├─▶ Fetch occupancy from Feast: room:{id}:occupancy_latest
   ├─▶ Apply HysteresisBandController.evaluate(predicted_value)
   ├─▶ If state change needed:
   │   ├─▶ DebounceEngine.should_allow(actuator_id, command_type)
   │   │   └─▶ If REJECTED: log + skip (no command)
   │   ├─▶ SafetyValidator.validate(command)
   │   │   └─▶ If REJECTED: log + alert + skip
   │   ├─▶ Build Command with command_id (UUID4) + checksum
   │   ├─▶ Publish to Kafka: campus.commands.output
   │   └─▶ Store pending command in Redis: cmd:pending:{command_id} (TTL=5min)

3. Actuator Gateway receives command from MQTT
   ├─▶ Check command_id dedup cache
   │   └─▶ If DUPLICATE: ACK with status=DUPLICATE
   ├─▶ Check TTL (reject if expired)
   ├─▶ Verify checksum
   ├─▶ Execute command on physical actuator (Modbus/BACnet write)
   └─▶ Publish ACK to MQTT: campus/commands/ack/{actuator_id}

4. Feedback Collector consumes ACK
   ├─▶ Update Redis: room:{id}:actuators (confirmed state)
   ├─▶ Delete Redis: cmd:pending:{command_id}
   ├─▶ Increment Redis: daily_count:{actuator_id}:{command_type}:{date}
   ├─▶ Publish to Kafka: campus.commands.ack (for ML feedback loop)
   └─▶ If ACK status != EXECUTED: alert operations team

5. If no ACK received within 30s:
   ├─▶ Retry once (same command_id)
   └─▶ If still no ACK: mark actuator as UNRESPONSIVE in Redis
       └─▶ Fallback to schedule_fallback.py for that room
```

### 5.3 REST API Endpoints (FastAPI)

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| `GET` | `/sensors/{room_id}/latest` | Latest sensor reading from Redis | JWT |
| `GET` | `/predictions/{room_id}` | Current ML prediction + confidence | JWT |
| `POST` | `/commands/{actuator_id}` | Send manual control command (enters debounce+safety) | JWT + role=operator |
| `POST` | `/overrides/{actuator_id}` | Set manual override (bypasses ML, TTL 2h max) | JWT + role=admin |
| `DELETE` | `/overrides/{actuator_id}` | Remove manual override, resume ML control | JWT + role=admin |
| `GET` | `/health/actuators` | Actuator connectivity status | JWT |
| `GET` | `/drift/report` | Latest model drift report | JWT + role=ml_engineer |

---

## 6. Infrastructure & Deployment

### 6.1 Docker Compose Stack (Local Development)

```yaml
# Key services (see infra/docker/docker-compose.yml for full file)
services:
  emqx:
    image: emqx/emqx:5.7
    ports: ["1883:1883", "8083:8083"]
    environment:
      EMQX_LOADED_PLUGINS: "emqx_rule_engine,emqx_schema_registry"
    volumes: ["./config/emqx:/loaded_plugins"]

  kafka:
    image: bitnami/kafka:3.7
    ports: ["9092:9092"]
    environment:
      KAFKA_KRAFT_MODE: "true"
      KAFKA_CFG_NODE_ID: 1
      KAFKA_CFG_PROCESS_ROLES: "broker,controller"

  spark-master:
    image: bitnami/spark:3.5
    ports: ["8080:8080", "7077:7077"]
    volumes: ["./src/processing:/opt/spark-apps"]

  minio:
    image: minio/minio:latest
    ports: ["9000:9000", "9001:9001"]
    command: server /data --console-address ":9001"
    volumes: ["minio-data:/data"]

  redis:
    image: redis/redis-stack:7.2
    ports: ["6379:6379"]
    command: redis-stack-server --maxmemory 2gb

  mlflow:
    image: ghcr.io/mlflow/mlflow:v2.18
    ports: ["5000:5000"]
    environment:
      MLFLOW_BACKEND_STORE_URI: "postgresql://mlflow:mlflow@postgres:5432/mlflow"
      MLFLOW_DEFAULT_ARTIFACT_ROOT: "s3://mlflow-artifacts/"
    depends_on: [postgres, minio]

  feast-online:
    build: { context: ., dockerfile: infra/docker/Dockerfile.feast }
    ports: ["6566:6566"]
    depends_on: [redis]

  inference-server:
    build: { context: ., dockerfile: infra/docker/Dockerfile.ml-serving }
    ports: ["8000:8000"]
    depends_on: [mlflow, redis, feast-online]

  actuator-gateway:
    build: { context: ., dockerfile: infra/docker/Dockerfile.actuator }
    ports: ["8001:8001"]
    depends_on: [emqx, redis, kafka]

  prometheus:
    image: prom/prometheus:v2.54
    ports: ["9090:9090"]
    volumes: ["./config/prometheus:/etc/prometheus"]

  grafana:
    image: grafana/grafana:11.3
    ports: ["3000:3000"]
    depends_on: [prometheus]
```

### 6.2 Kubernetes Production Deployment

| Component | K8s Resource | Replicas | HPA | Resource Limits |
|-----------|-------------|----------|-----|-----------------|
| EMQX | StatefulSet | 3 | - | 2CPU/4GB |
| Kafka (KRaft) | StatefulSet (Strimzi Operator) | 5 | - | 4CPU/8GB + PVC 500GB |
| Spark Streaming | Deployment | 3 | CPU>70% → 6 | 4CPU/8GB |
| ML Inference | Deployment | 2 | RPS>50 → 4 | 2CPU/4GB + GPU optional |
| Actuator Gateway | Deployment | 2 | - | 1CPU/2GB |
| Feast Online | Deployment | 2 | - | 1CPU/2GB |
| Redis | StatefulSet | 6 (3 master + 3 replica) | - | 2CPU/16GB |
| MLflow | Deployment | 1 | - | 2CPU/4GB |
| MinIO | StatefulSet | 4 | - | 2CPU/8GB + PVC 1TB |
| Prometheus | StatefulSet | 1 | - | 2CPU/4GB + PVC 100GB |
| Grafana | Deployment | 1 | - | 0.5CPU/1GB |
| Trino | Deployment | 1 coordinator + 2 workers | - | 4CPU/8GB |

---

## 7. Observability & Governance

### 7.1 Metrics (Prometheus)

| Metric | Type | Labels | Alert Threshold |
|--------|------|--------|-----------------|
| `campus_sensor_ingest_rate` | Counter | building, sensor_type | < 10/s per building |
| `campus_kafka_consumer_lag` | Gauge | topic, group_id | > 1000 records |
| `campus_inference_latency_seconds` | Histogram | model_name, model_version | p99 > 100ms |
| `campus_prediction_confidence` | Gauge | room_id, model_name | < 0.6 for 15 min |
| `campus_model_drift_score` | Gauge | model_name, feature_name | > 0.15 (KS statistic) |
| `campus_command_rejected_total` | Counter | actuator_id, rejection_reason | > 5/hour per actuator |
| `campus_actuator_ack_latency_seconds` | Histogram | actuator_id, command_type | p99 > 5s |
| `campus_daily_transition_count` | Gauge | actuator_id, command_type | > max_daily_transitions * 0.8 |

### 7.2 Data Governance

- **Schema Evolution**: Confluent Schema Registry with BACKWARD compatibility mode; breaking changes require new topic + migration
- **Data Lineage**: Spark lineage via OpenLineage + Marquez; tracks Bronze→Silver→Gold transformations
- **Access Control**: Kafka ACLs per service account; Delta Lake ACLs via Unity Catalog (Databricks) or S3 IAM policies; Redis AUTH + ACL
- **PII Handling**: CV occupancy counts only (no images stored); person_count is aggregated per room, never per individual
- **Audit Trail**: Every command logged to Delta Lake `gold.command_audit` with: command_id, actuator_id, value, source, model_version, confidence, rejection_reason (if any), ack_status, execution_ts

### 7.3 Disaster Recovery

| Component | RPO | RTO | Strategy |
|-----------|-----|-----|----------|
| Kafka | 0 (sync replication) | 5 min | 3x replication + min.insync.replicas=2 |
| Delta Lake | < 1 min | 10 min | S3 cross-region replication + Delta log backup |
| Redis | < 1 min | 2 min | Redis Sentinel + AOF persistence + replica |
| MLflow | < 5 min | 15 min | PostgreSQL backup + S3 artifact replication |
| Model Artifacts | 0 (immutable) | 5 min | ONNX files in S3 with versioning |

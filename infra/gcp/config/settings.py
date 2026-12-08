"""Cloud configuration for Smart-Eng pipeline (GCP or Azure).

All paths and endpoints are resolved from environment variables so the same
Python code runs locally, on GCP Dataproc, or Azure Synapse.

Set CLOUD_PROVIDER=gcp|azure|local (default: local).
Copy env/gcp.env.example or env/azure.env.example to .env and fill in values.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class CloudProvider(str, Enum):
    LOCAL = "local"
    GCP = "gcp"
    AZURE = "azure"


PROJECT_ROOT = Path(__file__).resolve().parents[2] / "project"
DATA_DIR = PROJECT_ROOT / "data"


def _provider() -> CloudProvider:
    raw = os.getenv("CLOUD_PROVIDER", "local").lower()
    try:
        return CloudProvider(raw)
    except ValueError:
        return CloudProvider.LOCAL


@dataclass(frozen=True)
class CloudSettings:
    provider: CloudProvider
    project_id: str
    region: str

    # Storage
    raw_uri: str
    delta_base: str
    checkpoint_base: str

    # Messaging
    kafka_bootstrap: str
    consumption_topic: str
    weather_topic: str

    # ML / serving
    mlflow_uri: str
    api_port: int

    @property
    def is_cloud(self) -> bool:
        return self.provider != CloudProvider.LOCAL

    @property
    def bronze_consumption(self) -> str:
        return f"{self.delta_base.rstrip('/')}/bronze/consumption"

    @property
    def bronze_weather(self) -> str:
        return f"{self.delta_base.rstrip('/')}/bronze/weather"

    @property
    def silver_consumption(self) -> str:
        return f"{self.delta_base.rstrip('/')}/silver/consumption"

    @property
    def silver_weather(self) -> str:
        return f"{self.delta_base.rstrip('/')}/silver/weather"

    @property
    def gold_hourly(self) -> str:
        return f"{self.delta_base.rstrip('/')}/gold/hourly_features"


def load_settings() -> CloudSettings:
    provider = _provider()

    if provider == CloudProvider.GCP:
        project = os.getenv("GCP_PROJECT_ID", "your-gcp-project")
        bucket_raw = os.getenv("GCS_RAW_BUCKET", f"smart-eng-raw-{project}")
        bucket_delta = os.getenv("GCS_DELTA_BUCKET", f"smart-eng-delta-{project}")
        return CloudSettings(
            provider=provider,
            project_id=project,
            region=os.getenv("GCP_REGION", "europe-west1"),
            raw_uri=f"gs://{bucket_raw}/ashrae",
            delta_base=f"gs://{bucket_delta}",
            checkpoint_base=f"gs://{bucket_delta}/checkpoints",
            kafka_bootstrap=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
            consumption_topic=os.getenv("PUBSUB_CONSUMPTION_TOPIC", "raw_consumption"),
            weather_topic=os.getenv("PUBSUB_WEATHER_TOPIC", "raw_weather"),
            mlflow_uri=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"),
            api_port=int(os.getenv("API_PORT", "8000")),
        )

    if provider == CloudProvider.AZURE:
        account = os.getenv("AZURE_STORAGE_ACCOUNT", "smartengdl")
        container = os.getenv("AZURE_CONTAINER", "delta")
        eh_ns = os.getenv("AZURE_EVENTHUB_NAMESPACE", "smart-eng-eh")
        return CloudSettings(
            provider=provider,
            project_id=os.getenv("AZURE_SUBSCRIPTION_ID", ""),
            region=os.getenv("AZURE_REGION", "westeurope"),
            raw_uri=f"abfss://{container}@{account}.dfs.core.windows.net/raw/ashrae",
            delta_base=f"abfss://{container}@{account}.dfs.core.windows.net",
            checkpoint_base=f"abfss://{container}@{account}.dfs.core.windows.net/checkpoints",
            kafka_bootstrap=os.getenv(
                "KAFKA_BOOTSTRAP_SERVERS",
                f"{eh_ns}.servicebus.windows.net:9093",
            ),
            consumption_topic=os.getenv("EVENTHUB_CONSUMPTION", "raw_consumption"),
            weather_topic=os.getenv("EVENTHUB_WEATHER", "raw_weather"),
            mlflow_uri=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"),
            api_port=int(os.getenv("API_PORT", "8000")),
        )

    # Local defaults (same as Smart-Eng docker-compose)
    return CloudSettings(
        provider=CloudProvider.LOCAL,
        project_id="local",
        region="local",
        raw_uri=str(DATA_DIR),
        delta_base=str(PROJECT_ROOT / "delta"),
        checkpoint_base=str(PROJECT_ROOT / "checkpoints"),
        kafka_bootstrap=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        consumption_topic="raw_consumption",
        weather_topic="raw_weather",
        mlflow_uri=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"),
        api_port=int(os.getenv("API_PORT", "8000")),
    )


settings = load_settings()

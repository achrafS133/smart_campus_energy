FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --default-timeout=300 --no-cache-dir -r requirements.txt

COPY main.py drift.py telemetry_loop.py mlops_status.py audit_generator.py online_features.py ./
# Populated by cloud/scripts/export_serving_model.py before Cloud Run deploy.
COPY model/ /app/model/
# UM6P forecast model baked by the CI `build-image` job (placeholder otherwise).
COPY um6p_artifacts/ /app/um6p_artifacts/

ENV MODEL_NAME=ashrae-xgboost-elec
ENV MODEL_STAGE=Production

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --log-level info"]

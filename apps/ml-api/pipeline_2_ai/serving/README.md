# Smart-Eng Prediction Service (serving)

This folder contains the FastAPI-based prediction service used by the Smart Energy project.

Quick start (from project root):

```bash
docker-compose build api mlflow
docker-compose up -d mlflow api
```

Health check (no model validation):

```bash
curl http://localhost:8000/health
```

Health check with inference validation (will run a sample prediction):

```bash
curl "http://localhost:8000/health?validate=true"
```

Single prediction example:

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "building_id": 1,
    "features": {
      "hour_sin": 0.0, "hour_cos": 1.0, "dow_sin": 0.0, "dow_cos": 1.0,
      "month_sin": 0.0, "month_cos": 1.0, "is_weekend": 0, "is_holiday": 0,
      "lag_1h": 10.0, "lag_24h": 12.0, "lag_168h": 11.0,
      "rolling_mean_24h": 11.0, "rolling_std_24h": 0.5,
      "rolling_mean_168h": 10.5, "rolling_std_168h": 0.6,
      "air_temperature": 20.0, "dew_temperature": 10.0, "wind_speed": 1.0,
      "cloud_coverage": 0.0, "sea_level_pressure": 1013.25,
      "HDD": 0.0, "CDD": 0.0, "temp_x_hour": 0.0, "square_feet": 1000.0
    }
  }'
```

Run integration tests (requires the API to be running on localhost:8000):

```bash
pip install -r requirements.txt
pytest -q
```

Notes:
- The service loads models from the MLflow registry; ensure `mlflow` service is available at `MLFLOW_TRACKING_URI`.
- Use `/reload-model` to force the service to reload the model after promoting a new version.

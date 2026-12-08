from datetime import timedelta
from pathlib import Path

from feast import Entity, FeatureService, FeatureView, Field, FileSource
from feast.types import Float32, Int32, String

REPO_ROOT = Path(__file__).resolve().parent
DATA_DIR = REPO_ROOT / "data"

building = Entity(
    name="building_id",
    join_keys=["building_id"],
    description="Campus building identifier (e.g. BLD-MAIN)",
)

room = Entity(
    name="room_id",
    join_keys=["room_id"],
    description="Room identifier within a building (e.g. R205)",
)

grid_zone = Entity(
    name="domain_code",
    join_keys=["domain_code"],
    description="ENTSO-E bidding zone EIC code",
)

sensor_raw_source = FileSource(
    name="um6p_hourly_demo_source",
    path=str(DATA_DIR / "um6p_demo.parquet"),
    timestamp_field="event_ts",
)

entsoe_grid_source = FileSource(
    name="entsoe_grid_demo_source",
    path=str(DATA_DIR / "entsoe_grid_demo.parquet"),
    timestamp_field="event_ts",
)

campus_hourly_power = FeatureView(
    name="campus_hourly_power",
    entities=[room],
    ttl=timedelta(hours=48),
    schema=[
        Field(name="power_kw_current", dtype=Float32),
        Field(name="temperature_c", dtype=Float32),
        Field(name="hour_sin", dtype=Float32),
        Field(name="hour_cos", dtype=Float32),
        Field(name="is_weekend", dtype=Int32),
    ],
    source=sensor_raw_source,
    tags={"team": "energy", "layer": "gold"},
)

entsoe_grid_load = FeatureView(
    name="entsoe_grid_load",
    entities=[grid_zone],
    ttl=timedelta(hours=72),
    schema=[
        Field(name="grid_load_mw", dtype=Float32),
        Field(name="metric_type", dtype=String),
        Field(name="unit", dtype=String),
    ],
    source=entsoe_grid_source,
    tags={"team": "energy", "layer": "exogenous", "source": "entsoe"},
)

energy_prediction_service = FeatureService(
    name="energy_prediction_service",
    features=[campus_hourly_power, entsoe_grid_load],
)

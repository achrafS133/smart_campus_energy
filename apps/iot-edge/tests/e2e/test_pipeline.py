from __future__ import annotations

import pytest


class TestEndToEndPipeline:
    @pytest.mark.e2e
    def test_sensor_to_actuator_flow(self):
        pytest.skip("Requires full stack: MQTT → Kafka → Spark → ML → Actuator")

    @pytest.mark.e2e
    def test_cv_occupancy_to_command(self):
        pytest.skip("Requires RTSP stream + CV + MQTT + Kafka")

    @pytest.mark.e2e
    def test_drift_detection_to_alert(self):
        pytest.skip("Requires ML serving + drift detector + alert manager")

    @pytest.mark.e2e
    def test_manual_override_lifecycle(self):
        pytest.skip("Requires API + Redis + Actuator gateway")

    @pytest.mark.e2e
    def test_schedule_fallback_on_ml_failure(self):
        pytest.skip("Requires ML serving down + schedule fallback + actuator")

    @pytest.mark.e2e
    def test_feedback_loop_closes(self):
        pytest.skip("Requires command → ACK → feedback collector → Redis update")

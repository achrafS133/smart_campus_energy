"""Unit tests for ENTSO-E XML parsing."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.ingestion.entsoe_parser import parse_entsoe_load_xml

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Publication_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3">
  <TimeSeries>
    <measureUnit.name>MW</measureUnit.name>
    <Period>
      <timeInterval>
        <start>202401010000</start>
        <end>202401010200</end>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point>
        <position>1</position>
        <quantity>1523.5</quantity>
      </Point>
      <Point>
        <position>2</position>
        <quantity>1498.0</quantity>
      </Point>
    </Period>
  </TimeSeries>
</Publication_MarketDocument>
"""


def test_parse_entsoe_load_xml_returns_utc_points() -> None:
    points = parse_entsoe_load_xml(SAMPLE_XML, domain_code="10YMA-ZAEC---Q")
    assert len(points) == 2
    assert points[0].value == pytest.approx(1523.5)
    assert points[0].unit == "MW"
    assert points[0].metric_type == "actual_load"
    assert points[0].event_ts == datetime(2024, 1, 1, 0, 0, tzinfo=UTC)
    assert points[1].event_ts == datetime(2024, 1, 1, 1, 0, tzinfo=UTC)


def test_parse_entsoe_load_xml_empty_raises() -> None:
    with pytest.raises(ValueError, match="empty"):
        parse_entsoe_load_xml("", domain_code="10YMA-ZAEC---Q")


ISO_SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Publication_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3">
  <TimeSeries>
    <measureUnit.name>MW</measureUnit.name>
    <Period>
      <timeInterval>
        <start>2024-11-13T12:00Z</start>
        <end>2024-11-13T14:00Z</end>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point>
        <position>1</position>
        <quantity>28500.0</quantity>
      </Point>
    </Period>
  </TimeSeries>
</Publication_MarketDocument>
"""


def test_parse_entsoe_load_xml_iso8601_start() -> None:
    points = parse_entsoe_load_xml(ISO_SAMPLE_XML, domain_code="10YES-REE------0")
    assert len(points) == 1
    assert points[0].value == pytest.approx(28500.0)
    assert points[0].event_ts == datetime(2024, 11, 13, 12, 0, tzinfo=UTC)

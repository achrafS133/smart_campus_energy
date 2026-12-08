"""Parse ENTSO-E Transparency Platform XML into normalized load points."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from typing import Iterable

from src.ingestion.entsoe_models import EntsoeLoadPoint

_NS = {"ns": "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"}


def _parse_entsoe_timestamp(raw: str) -> datetime:
    """Parse ENTSO-E timestamps (ISO-8601 or compact ``YYYYMMDDHHMM``)."""
    text = raw.strip()
    if not text:
        raise ValueError("invalid ENTSO-E timestamp: empty")

    # Live API responses often use ISO-8601, e.g. 2024-11-13T12:00Z
    if "T" in text or "-" in text:
        normalized = text.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)

    if len(text) < 12:
        raise ValueError(f"invalid ENTSO-E timestamp: {raw!r}")
    return datetime.strptime(text[:12], "%Y%m%d%H%M").replace(tzinfo=UTC)


def _local_name(tag: str) -> str:
    return tag.split("}")[-1] if "}" in tag else tag


def _iter_elements(root: ET.Element, name: str) -> Iterable[ET.Element]:
    for elem in root.iter():
        if _local_name(elem.tag) == name:
            yield elem


def parse_entsoe_load_xml(
    xml_text: str,
    *,
    domain_code: str,
    default_unit: str = "MW",
) -> list[EntsoeLoadPoint]:
    """Extract realised system total load (A65/A16) points from ENTSO-E XML.

    Args:
        xml_text: Raw XML response body from the ENTSO-E REST API.
        domain_code: Bidding zone EIC code used in the request.
        default_unit: Unit fallback when ``quantity_MW`` is absent.

    Returns:
        Ordered list of ``EntsoeLoadPoint`` records with UTC ``event_ts``.

    Raises:
        ValueError: If XML is empty or contains no time series points.
    """
    if not xml_text.strip():
        raise ValueError("empty ENTSO-E XML payload")

    root = ET.fromstring(xml_text)
    points: list[EntsoeLoadPoint] = []

    for series in _iter_elements(root, "TimeSeries"):
        unit = default_unit
        for measure in series.iter():
            if _local_name(measure.tag) == "measureUnit.name":
                unit = (measure.text or default_unit).strip()
                break

        for period in _iter_elements(series, "Period"):
            start_el = next(_iter_elements(period, "start"), None)
            if start_el is None or not start_el.text:
                continue
            period_start = _parse_entsoe_timestamp(start_el.text)

            resolution_el = next(_iter_elements(period, "resolution"), None)
            step_minutes = 60
            if resolution_el is not None and resolution_el.text:
                # ISO 8601 duration e.g. PT60M
                res = resolution_el.text.strip().upper()
                if res.startswith("PT") and res.endswith("M"):
                    try:
                        step_minutes = int(res[2:-1])
                    except ValueError:
                        step_minutes = 60

            for point in _iter_elements(period, "Point"):
                pos_el = next(_iter_elements(point, "position"), None)
                qty_el = next(_iter_elements(point, "quantity"), None)
                if pos_el is None or qty_el is None:
                    continue
                position = int(pos_el.text or "1")
                quantity = float(qty_el.text or "0")
                event_ts = period_start + timedelta(minutes=step_minutes * (position - 1))
                points.append(
                    EntsoeLoadPoint(
                        domain_code=domain_code,
                        metric_type="actual_load",
                        document_type="A65",
                        process_type="A16",
                        unit=unit,
                        value=quantity,
                        event_ts=event_ts,
                        position=position,
                    )
                )

    if not points:
        raise ValueError("no load points found in ENTSO-E XML")

    return sorted(points, key=lambda p: p.event_ts)


def parse_entsoe_ack_reason(xml_text: str) -> str | None:
    """Extract human-readable reason from an ENTSO-E acknowledgement document."""
    if "Acknowledgement_MarketDocument" not in xml_text:
        return None
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return "Acknowledgement document (unparseable XML)"
    parts: list[str] = []
    for reason in _iter_elements(root, "Reason"):
        code_el = next(_iter_elements(reason, "code"), None)
        text_el = next(_iter_elements(reason, "text"), None)
        code = (code_el.text or "").strip() if code_el is not None else ""
        text = (text_el.text or "").strip() if text_el is not None else ""
        if code or text:
            parts.append(f"{code}: {text}".strip(": "))
    return "; ".join(parts) if parts else "Acknowledgement (no reason text)"

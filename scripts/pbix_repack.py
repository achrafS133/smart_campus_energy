#!/usr/bin/env python3
"""
Repack a .pbix while preserving Power BI Desktop ZIP conventions.

Power BI expects:
  - Original entry order (Version first, DataModel last)
  - DataModel stored uncompressed (ZIP_STORED)

Both build_powerbi_report.py and inject_powerbi_measures.py must use this helper
instead of alphabetical re-pack with ZIP_DEFLATED everywhere.
"""

from __future__ import annotations

import zipfile
from pathlib import Path


def repack_pbix(
    source_pbix: Path,
    output_pbix: Path,
    replacements: dict[str, bytes] | None = None,
) -> None:
    """Write output_pbix using source zip order/compression, optionally replacing members."""
    replacements = replacements or {}

    with zipfile.ZipFile(source_pbix, "r") as zin:
        if output_pbix.exists():
            output_pbix.unlink()
        with zipfile.ZipFile(output_pbix, "w") as zout:
            for info in zin.infolist():
                data = replacements.get(info.filename, zin.read(info.filename))
                new_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
                new_info.compress_type = info.compress_type
                new_info.external_attr = info.external_attr
                new_info.create_system = info.create_system
                new_info.create_version = info.create_version
                new_info.extract_version = info.extract_version
                new_info.flag_bits = info.flag_bits
                zout.writestr(new_info, data, compress_type=info.compress_type)


def validate_pbix_zip(path: Path) -> list[str]:
    """Return list of validation warnings (empty = structurally OK)."""
    warnings: list[str] = []
    with zipfile.ZipFile(path, "r") as z:
        names = z.namelist()
        if names and names[0] != "Version":
            warnings.append(f"First entry should be Version, got {names[0]!r}")
        if names and names[-1] != "DataModel":
            warnings.append(f"Last entry should be DataModel, got {names[-1]!r}")
        if "DataModel" in names:
            dm = z.getinfo("DataModel")
            if dm.compress_type != zipfile.ZIP_STORED:
                warnings.append(
                    f"DataModel must be ZIP_STORED (0), got compress_type={dm.compress_type}"
                )
    return warnings

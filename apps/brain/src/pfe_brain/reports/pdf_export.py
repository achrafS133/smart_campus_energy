"""Professional server-side PDF — branded like Affiche HD (UMI/UM6P)."""

from __future__ import annotations

import io
import re
from pathlib import Path

from fpdf import FPDF

from pfe_brain.config import Settings, get_settings
from pfe_brain.reports.campus_daily import build_campus_report
from pfe_brain.reports.energy_analysis import BRANDING, build_energy_context, get_chart_bytes
from pfe_brain.reports.poster_export import resolve_devi

NAVY = (3, 45, 96)
GOLD = (201, 162, 39)
GREEN = (46, 132, 74)
MUTED = (90, 90, 90)
BORDER = (216, 221, 230)
BG = (250, 251, 252)


def _fmt_num(n, dec: int = 0) -> str:
    if n is None:
        return "-"
    try:
        num = float(n)
    except (TypeError, ValueError):
        return "-"
    fixed = f"{num:.{dec}f}"
    parts = fixed.split(".")
    parts[0] = f"{int(parts[0]):,}".replace(",", " ")
    return parts[0] if dec == 0 else f"{parts[0]},{parts[1]}"


def _clean(text: str) -> str:
    if not text:
        return ""
    t = text.replace("\r\n", "\n")
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"^#+\s*", "", t, flags=re.MULTILINE)
    t = t.replace("\u202f", " ").replace("\u00a0", " ")
    t = t.replace("\u2192", "->").replace("\u00b7", " - ")
    return t.encode("latin-1", errors="replace").decode("latin-1")


def _is_table_row(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and s.count("|") >= 2


def _is_table_separator(line: str) -> bool:
    s = line.strip().strip("|")
    if not s:
        return False
    return bool(re.match(r"^[\s:\-|]+$", s))


def _parse_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _parse_markdown_table(table_lines: list[str]) -> tuple[list[str], list[list[str]]]:
    headers = _parse_table_row(table_lines[0])
    rows: list[list[str]] = []
    for line in table_lines[2:]:
        if _is_table_row(line):
            row = _parse_table_row(line)
            if len(row) < len(headers):
                row.extend([""] * (len(headers) - len(row)))
            rows.append(row[: len(headers)])
    return headers, rows


def _table_col_widths(n_cols: int, total: float = 182.0) -> list[float]:
    presets: dict[int, list[float]] = {
        2: [58.0, 124.0],
        3: [56.0, 36.0, 90.0],
        4: [44.0, 24.0, 26.0, 88.0],
        5: [36.0, 22.0, 22.0, 44.0, 58.0],
    }
    if n_cols in presets:
        return presets[n_cols]
    width = total / max(n_cols, 1)
    return [width] * n_cols


def _column_alignments(headers: list[str]) -> list[str]:
    aligns: list[str] = []
    for idx, header in enumerate(headers):
        h = header.lower()
        if any(k in h for k in ("kwh", "mad", "%", "pct", "cout", "cost", "pic", "tarif")):
            aligns.append("R")
        elif idx > 0 and re.search(r"\d", header):
            aligns.append("R")
        else:
            aligns.append("L")
    return aligns


def _is_heading_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if re.match(r"^#{1,4}\s+\S", s):
        return True
    if re.match(r"^\d+\.\s+\S", s):
        return True
    return bool(re.match(r"^(SYNTHESE|ANALYSE|BILAN|RECOMMANDATIONS)\b", s, re.I))


def _normalize_heading(line: str) -> str:
    s = line.strip()
    s = re.sub(r"^#+\s*", "", s)
    return _clean(s)


def iter_answer_blocks(text: str):
    lines = text.replace("\r\n", "\n").split("\n")
    buffer: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if _is_table_row(line) and i + 1 < len(lines) and _is_table_separator(lines[i + 1]):
            if buffer:
                yield ("para", "\n".join(buffer).strip())
                buffer = []
            block = [line]
            i += 1
            block.append(lines[i])
            i += 1
            while i < len(lines) and _is_table_row(lines[i]):
                block.append(lines[i])
                i += 1
            yield ("table", _parse_markdown_table(block))
            continue
        if _is_heading_line(line):
            if buffer:
                yield ("para", "\n".join(buffer).strip())
                buffer = []
            yield ("heading", _normalize_heading(line))
            i += 1
            continue
        if not line.strip():
            if buffer:
                yield ("para", "\n".join(buffer).strip())
                buffer = []
            i += 1
            continue
        buffer.append(line)
        i += 1
    if buffer:
        yield ("para", "\n".join(buffer).strip())


def _font_paths() -> dict[str, str | None]:
    paths: dict[str, str | None] = {"regular": None, "bold": None, "italic": None}
    try:
        import fpdf

        base = Path(fpdf.__file__).resolve().parent / "font"
        for key, name in (
            ("regular", "DejaVuSans.ttf"),
            ("bold", "DejaVuSans-Bold.ttf"),
            ("italic", "DejaVuSans-Oblique.ttf"),
        ):
            p = base / name
            paths[key] = str(p) if p.exists() else None
    except Exception:
        pass
    return paths


class CampusPdf(FPDF):
    PAGE_BOTTOM = 268.0
    CHART_MAX_H = 68.0

    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(14, 14, 14)
        self._fonts = _font_paths()
        self._body = "Helvetica"
        self._bold = "Helvetica"
        self._italic = "Helvetica"
        if self._fonts["regular"]:
            self.add_font("DejaVu", "", self._fonts["regular"])
            self._body = "DejaVu"
            if self._fonts["bold"]:
                self.add_font("DejaVu", "B", self._fonts["bold"])
                self._bold = "DejaVu"
            if self._fonts["italic"]:
                self.add_font("DejaVu", "I", self._fonts["italic"])
                self._italic = "DejaVu"

    def _font(self, size: int, style: str = "") -> None:
        if self._fonts["regular"]:
            self.set_font("DejaVu", style=style, size=size)
        else:
            self.set_font("Helvetica", style=style, size=size)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_draw_color(*GOLD)
        self.line(14, self.get_y(), 196, self.get_y())
        self.ln(2)
        self._font(7)
        self.set_text_color(*MUTED)
        self.cell(0, 4, _clean("Smart Campus Energy  |  Achraf ER-RAHOUTI  |  UMI Meknes  |  UM6P Benguerir  |  PFE 2025-2026"), align="C")

    def header_banner(
        self,
        project: str,
        product: str,
        author_line: str,
        subtitle: str,
        generated_at: str,
    ) -> None:
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 210, 32, style="F")
        self.set_fill_color(*GOLD)
        self.rect(0, 0, 210, 2.5, style="F")
        self.set_text_color(255, 255, 255)
        self.set_xy(14, 8)
        self._font(15, "B")
        self.cell(0, 7, _clean("RAPPORT ENERGETIQUE CAMPUS"), ln=True)
        self.set_x(14)
        self._font(10, "B")
        self.set_text_color(*GOLD)
        self.cell(0, 5, _clean(project), ln=True)
        self.set_x(14)
        self._font(9)
        self.set_text_color(230, 235, 240)
        self.cell(0, 4, _clean(product), ln=True)
        self.set_x(14)
        self._font(8)
        self.set_text_color(200, 210, 225)
        self.cell(0, 4, _clean(author_line), ln=True)
        self.set_x(14)
        self.cell(0, 4, _clean(f"{subtitle}  |  {generated_at}"), ln=True)
        self.set_y(38)

    def devi_box(self, devi: str) -> None:
        if not devi.strip():
            return
        self._ensure_space(24)
        self.ln(2)
        y0 = self.get_y()
        self.set_xy(18, y0 + 2)
        self._font(9, "B")
        self.set_text_color(*GOLD)
        self.cell(0, 4, "SYNTHESE POETIQUE", ln=True)
        self.set_x(18)
        self._font(10, "I")
        self.set_text_color(*NAVY)
        self.multi_cell(174, 5, _clean(devi))
        y1 = self.get_y()
        box_h = max(22.0, y1 - y0 + 4)
        self.set_draw_color(*GOLD)
        self.set_line_width(0.6)
        self.rect(14, y0, 182, box_h, style="D")
        self.set_y(y0 + box_h + 3)
        self.set_line_width(0.2)

    def kpi_grid(self, items: list[tuple[str, str]]) -> None:
        if not items:
            return
        self.ln(2)
        col_w, row_h, gap = 44, 16, 2
        rows_used = min(2, (len(items) + 3) // 4)
        grid_h = rows_used * (row_h + gap) + 4
        self._ensure_space(grid_h)
        y_start = self.get_y()
        max_y = y_start
        for i, (label, value) in enumerate(items[:8]):
            col, row = i % 4, i // 4
            x = 14 + col * (col_w + gap)
            y = y_start + row * (row_h + gap)
            self.set_xy(x, y)
            self.set_draw_color(*BORDER)
            self.set_fill_color(255, 255, 255)
            self.rect(x, y, col_w, row_h, style="FD")
            self.set_xy(x + 2, y + 3)
            self._font(7)
            self.set_text_color(*MUTED)
            self.cell(col_w - 4, 4, _clean(label))
            self.set_xy(x + 2, y + 9)
            self._font(9, "B")
            self.set_text_color(*NAVY)
            self.cell(col_w - 4, 5, _clean(value))
            max_y = max(max_y, y + row_h)
        self.set_y(max_y + 6)

    def _ensure_space(self, height_mm: float) -> None:
        if self.get_y() + height_mm > self.PAGE_BOTTOM:
            self.add_page()

    def section(self, title: str) -> None:
        self._ensure_space(14)
        self.ln(3)
        y = self.get_y()
        self.set_fill_color(*GOLD)
        self.rect(14, y, 3.5, 7, style="F")
        self.set_xy(20, y)
        self._font(11, "B")
        self.set_text_color(*NAVY)
        self.multi_cell(176, 6, _clean(title))
        self._font(9)
        self.set_text_color(40, 40, 40)
        self.set_x(14)

    def row(self, label: str, value: str, bold: bool = False) -> None:
        self._ensure_space(8)
        self._font(9, "B" if bold else "")
        y = self.get_y()
        self.set_xy(14, y)
        self.cell(88, 6, _clean(label))
        self.set_xy(102, y)
        self._font(9, "B" if bold else "")
        if bold:
            self.set_text_color(*NAVY)
        self.cell(94, 6, _clean(value), ln=True)
        self.set_text_color(40, 40, 40)
        self.set_x(14)

    def para(self, text: str, size: int = 9) -> None:
        if not text or not text.strip():
            return
        self._ensure_space(12)
        self.set_x(14)
        self._font(size)
        self.multi_cell(182, 5, _clean(text))
        self.ln(1)
        self.set_x(14)

    def subheading(self, title: str) -> None:
        if not title.strip():
            return
        self._ensure_space(10)
        self.ln(2)
        self._font(9, "B")
        self.set_text_color(*NAVY)
        self.set_x(14)
        self.multi_cell(182, 5, _clean(title))
        self.ln(1)
        self._font(9)
        self.set_text_color(40, 40, 40)
        self.set_x(14)

    def _cell_height(self, width: float, text: str, line_h: float, align: str, style: str = "") -> float:
        self._font(8, style)
        return self.multi_cell(
            width,
            line_h,
            _clean(text),
            align=align,
            dry_run=True,
            output="HEIGHT",
        )

    def data_table(self, headers: list[str], rows: list[list[str]]) -> None:
        if not headers:
            return
        n_cols = len(headers)
        widths = _table_col_widths(n_cols)
        aligns = _column_alignments(headers)
        line_h = 4.5
        pad = 1.5
        x0 = 14.0

        def normalized_row(cells: list[str]) -> list[str]:
            padded = list(cells[:n_cols])
            if len(padded) < n_cols:
                padded.extend([""] * (n_cols - len(padded)))
            return padded

        def row_height(cells: list[str], style: str = "") -> float:
            max_h = line_h
            for idx, cell in enumerate(cells):
                inner_w = max(8.0, widths[idx] - 2 * pad)
                max_h = max(max_h, self._cell_height(inner_w, cell, line_h, aligns[idx], style))
            return max_h + 2 * pad

        header_cells = normalized_row(headers)
        hdr_h = row_height(header_cells, "B")
        self._ensure_space(hdr_h + 4)
        y0 = self.get_y()
        x = x0
        for idx, header in enumerate(header_cells):
            w = widths[idx]
            inner_w = max(8.0, w - 2 * pad)
            self.set_fill_color(*NAVY)
            self.set_draw_color(*NAVY)
            self.rect(x, y0, w, hdr_h, style="FD")
            self.set_xy(x + pad, y0 + pad)
            self._font(8, "B")
            self.set_text_color(255, 255, 255)
            self.multi_cell(inner_w, line_h, _clean(header), align=aligns[idx])
            x += w
        self.set_y(y0 + hdr_h)

        for row_idx, row in enumerate(rows):
            cells = normalized_row(row)
            rh = row_height(cells)
            self._ensure_space(rh + 2)
            y0 = self.get_y()
            x = x0
            fill = (248, 249, 251) if row_idx % 2 else (255, 255, 255)
            for idx, cell in enumerate(cells):
                w = widths[idx]
                inner_w = max(8.0, w - 2 * pad)
                self.set_fill_color(*fill)
                self.set_draw_color(*BORDER)
                self.rect(x, y0, w, rh, style="FD")
                self.set_xy(x + pad, y0 + pad)
                self._font(8)
                self.set_text_color(40, 40, 40)
                self.multi_cell(inner_w, line_h, _clean(cell), align=aligns[idx])
                x += w
            self.set_y(y0 + rh)
        self.ln(3)
        self.set_x(14)

    def render_answer_content(self, text: str) -> None:
        if not text or not text.strip():
            return
        for kind, payload in iter_answer_blocks(text):
            if kind == "heading":
                self.subheading(str(payload))
            elif kind == "table":
                headers, rows = payload
                self.data_table(headers, rows)
            else:
                self.para(str(payload))

    def _chart_size_mm(self, raw: bytes, width_mm: float = 182.0) -> tuple[float, float]:
        try:
            from PIL import Image

            with Image.open(io.BytesIO(raw)) as img:
                iw, ih = img.size
            if iw <= 0:
                return width_mm, self.CHART_MAX_H
            chart_h = width_mm * ih / iw
            if chart_h > self.CHART_MAX_H:
                width_mm = self.CHART_MAX_H * iw / ih
                chart_h = self.CHART_MAX_H
            return width_mm, chart_h
        except Exception:
            return width_mm, self.CHART_MAX_H

    def chart_block(self, raw: bytes, title: str) -> None:
        chart_w, chart_h = self._chart_size_mm(raw)
        block_h = 7 + chart_h + 12
        self._ensure_space(block_h)
        self.ln(3)
        self._font(8, "B")
        self.set_text_color(*NAVY)
        self.cell(0, 5, _clean(title), ln=True)
        self.image(io.BytesIO(raw), x=14, w=chart_w, h=chart_h)
        self.ln(12)


def build_report_pdf(
    *,
    question: str = "",
    answer: str = "",
    citations: list | None = None,
    model: str = "",
    task_type: str = "",
    critic_verdict: str = "",
    grounded: bool = True,
    settings: Settings | None = None,
) -> bytes:
    settings = settings or get_settings()
    report = build_campus_report(
        settings,
        question=question,
        answer=answer,
        citations=citations or [],
        model=model,
        task_type=task_type,
        critic_verdict=critic_verdict,
        grounded=grounded,
    )

    energy = {}
    if question.strip():
        energy = build_energy_context(question, settings)
        report["branding"] = energy.get("branding", BRANDING)
        report["loss_analysis"] = energy.get("loss_analysis", {})
        report["recommendations"] = energy.get("recommendations", [])
        report["charts"] = energy.get("charts", [])
        report["time_context"] = energy.get("time_context", {})

    brand = report.get("branding") or BRANDING
    time_ctx = report.get("time_context") or energy.get("time_context") or {}
    dept = energy.get("department") or {}
    loss = report.get("loss_analysis") or {}
    e = report.get("energy") or {}
    b = report.get("budget") or {}
    s = report.get("savings") or {}
    ml = report.get("ml") or {}
    tariff = b.get("tariff_mad_per_kwh") or settings.energy_tariff_mad_per_kwh

    devi = resolve_devi(
        answer,
        question,
        time_ctx=time_ctx,
        department=dept,
        loss_analysis=loss if loss.get("total_kwh") is not None else energy.get("loss_analysis"),
        data_grounded=bool(energy.get("data_grounded", not energy.get("filter_note"))),
    )

    period = time_ctx.get("label") or report.get("period", "24h")
    dept_lbl = dept.get("label", "Campus global") if dept else "Campus global"
    subtitle = f"{period}  -  {dept_lbl}  -  {brand.get('academic_year', '2025-2026')}"

    pdf = CampusPdf()
    pdf.add_page()
    pdf.set_fill_color(*BG)
    pdf.rect(0, 32, 210, 297, style="F")

    pdf.header_banner(
        project=brand.get("project", "Smart Campus Energy"),
        product=brand.get("product", "Campus Energy Advisor"),
        author_line=f"{brand.get('author', 'Achraf ER-RAHOUTI')}  -  {brand.get('institutions', 'UMI / UM6P')}",
        subtitle=subtitle,
        generated_at=report.get("generated_at", ""),
    )

    pdf.set_text_color(*MUTED)
    pdf.para(report.get("disclaimer", ""), size=8)

    pdf.devi_box(devi)

    kpis: list[tuple[str, str]] = []
    if loss.get("total_kwh") is not None:
        kpis = [
            ("Consommation", f"{_fmt_num(loss.get('total_kwh'), 1)} kWh"),
            ("Pertes", f"{_fmt_num(loss.get('loss_kwh'), 1)} kWh"),
            ("Cout pertes", f"{_fmt_num(float(loss.get('loss_kwh', 0)) * tariff, 2)} MAD"),
            ("Pic horaire", f"{_fmt_num(loss.get('peak_kw'), 1)} kW"),
            ("Temperature", f"{_fmt_num(loss.get('avg_temperature_c'), 1)} C"),
            ("Humidite", f"{_fmt_num(loss.get('avg_humidity_pct'), 1)} %"),
            ("Economies poss.", f"{_fmt_num(energy.get('total_savings_mad', s.get('savings_mad_24h')), 0)} MAD"),
            ("Optimal estime", f"{_fmt_num(loss.get('optimal_kwh'), 1)} kWh"),
        ]
    else:
        kpis = [
            ("Conso. 24h", f"{_fmt_num(e.get('consumption_kwh_24h'), 1)} kWh"),
            ("Conso. 7 j", f"{_fmt_num(e.get('consumption_kwh_7d'), 1)} kWh"),
            ("Cout 24h", f"{_fmt_num(b.get('cost_mad_24h'), 2)} MAD"),
            ("Pic 24h", f"{_fmt_num(e.get('peak_kw_24h'), 1)} kW"),
            ("Temperature", f"{_fmt_num(e.get('avg_temperature_c'), 1)} C"),
            ("Humidite", f"{_fmt_num(e.get('avg_humidity_pct'), 1)} %"),
            ("Eco. 24h", f"{_fmt_num(s.get('savings_mad_24h'), 2)} MAD"),
            ("MAPE prod.", str(ml.get("production_mape", "-"))),
        ]
    pdf.kpi_grid(kpis)

    pdf.section(f"SYNTHESE CONSOMMATION ({period})")
    pdf.row("Consommation 24h", f"{_fmt_num(e.get('consumption_kwh_24h'), 1)} kWh", bold=True)
    pdf.row("Consommation 7 jours", f"{_fmt_num(e.get('consumption_kwh_7d'), 1)} kWh")
    pdf.row("Pic horaire 24h", f"{_fmt_num(e.get('peak_kw_24h'), 1)} kW")
    pdf.row("Temperature / Humidite", f"{_fmt_num(e.get('avg_temperature_c'), 1)} C / {_fmt_num(e.get('avg_humidity_pct'), 1)} %")

    if loss.get("loss_kwh") is not None:
        pdf.section("ANALYSE DES PERTES")
        pdf.row("Consommation analysee", f"{_fmt_num(loss.get('total_kwh'), 1)} kWh", bold=True)
        pdf.row("Optimal estime", f"{_fmt_num(loss.get('optimal_kwh'), 1)} kWh")
        pdf.row(
            "Pertes totales",
            f"{_fmt_num(loss.get('loss_kwh'), 1)} kWh ({_fmt_num(loss.get('loss_pct'), 1)} %)",
            bold=True,
        )
        pdf.row("Cout des pertes", f"{_fmt_num(float(loss.get('loss_kwh', 0)) * tariff, 2)} MAD", bold=True)
        bd = loss.get("breakdown") or {}
        if bd:
            pdf.row("HVAC / Pic / Veille / Anomalies",
                    f"{_fmt_num(bd.get('hvac_overshoot_kwh'), 1)} / "
                    f"{_fmt_num(bd.get('peak_demand_kwh'), 1)} / "
                    f"{_fmt_num(bd.get('standby_idle_kwh'), 1)} / "
                    f"{_fmt_num(bd.get('anomalies_kwh'), 1)} kWh")

    pdf.section("BUDGET ESTIME (tarif reference)")
    pdf.row("Tarif", f"{_fmt_num(b.get('tariff_mad_per_kwh'), 2)} MAD/kWh")
    pdf.row("Cout 24h", f"{_fmt_num(b.get('cost_mad_24h'), 2)} MAD", bold=True)
    pdf.row("Cout 7 jours", f"{_fmt_num(b.get('cost_mad_7d'), 2)} MAD")
    pdf.row("Budget mensuel estime", f"{_fmt_num(b.get('monthly_estimate_mad'), 0)} MAD", bold=True)

    pdf.section("ECONOMIES POTENTIELLES (pilotage intelligent)")
    pdf.row("Objectif optimisation", f"{_fmt_num(s.get('optimization_target_pct'), 1)} %")
    pdf.row(
        "Economie 24h",
        f"{_fmt_num(s.get('savings_kwh_24h'), 1)} kWh / {_fmt_num(s.get('savings_mad_24h'), 2)} MAD",
        bold=True,
    )
    pdf.row("Economie mensuelle est.", f"{_fmt_num(s.get('savings_mad_month_est'), 0)} MAD", bold=True)
    pdf.para(s.get("scenario") or "")

    recs = report.get("recommendations") or []
    if recs:
        pdf.section("RECOMMANDATIONS ECONOMISTES")
        for i, rec in enumerate(recs[:5], 1):
            pdf.para(
                f"{i}. [{rec.get('priority', '').upper()}] {rec.get('action', '')} "
                f"-> ~{_fmt_num(rec.get('savings_kwh_est'), 1)} kWh / "
                f"{_fmt_num(rec.get('savings_mad_est'), 2)} MAD"
            )

    chart_titles = {
        "consumption": "Graphique 1 - Consommation et temperature",
        "loss": "Graphique 2 - Repartition des pertes",
        "savings": "Graphique 3 - Potentiel d'economie",
    }
    charts = report.get("charts") or []
    if charts:
        pdf.add_page()
        pdf.section("GRAPHIQUES ENERGETIQUES")
        for chart in charts[:3]:
            raw = get_chart_bytes(chart.get("id", ""))
            if raw:
                pdf.chart_block(raw, chart_titles.get(chart.get("kind", ""), "Graphique energie"))

    pdf.section("PERFORMANCE MODELE ML")
    pdf.row("Modele production", f"{ml.get('production_model', '-')} (MAPE {ml.get('production_mape', '-')})")
    pdf.row("Baseline Persistence", f"MAPE {ml.get('baseline_persistence_mape', '-')}")
    pdf.row("Exemple API /predict", f"{_fmt_num(ml.get('api_predict_sample_kwh'), 2)} kWh")

    buildings = report.get("buildings") or []
    if buildings:
        pdf.section("REPARTITION BATIMENTS (jumeau numerique)")
        for bld in buildings:
            pdf.row(
                bld.get("id", ""),
                f"{_fmt_num(bld.get('kwh_est'), 0)} kWh - {_fmt_num(bld.get('anomalies'), 0)} anomalies",
            )

    concl = report.get("conclusion") or {}
    if concl.get("question") or concl.get("answer"):
        pdf.section("CONCLUSION & ANALYSE CHATBOT")
        if concl.get("question"):
            pdf._font(9, "B")
            pdf.cell(0, 5, "Question", ln=True)
            pdf.para(concl["question"])
        if concl.get("answer"):
            pdf._font(9, "B")
            pdf.cell(0, 5, "Synthese Campus Energy Advisor", ln=True)
            pdf.render_answer_content(concl["answer"])
        pdf.row("Modele LLM", (concl.get("model") or "").split("/")[-1] or "-")
        verdict = concl.get("critic_verdict") or "-"
        if concl.get("grounded"):
            verdict += " (ancre)"
        pdf.row("Verification Critic", verdict)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")

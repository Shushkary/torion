"""PDF export for the non-clinical visit summary."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def write_visit_summary_pdf(summary: dict[str, Any], output: str | Path) -> Path:
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    regular, bold = _register_fonts()

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "TorionTitle",
        parent=styles["Title"],
        fontName=bold,
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17324D"),
        spaceAfter=8,
    )
    heading = ParagraphStyle(
        "TorionHeading",
        parent=styles["Heading2"],
        fontName=bold,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#17324D"),
        spaceBefore=8,
        spaceAfter=5,
    )
    body = ParagraphStyle(
        "TorionBody",
        parent=styles["BodyText"],
        fontName=regular,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#263238"),
    )
    small = ParagraphStyle("TorionSmall", parent=body, fontSize=7.5, leading=9)
    cell = ParagraphStyle("TorionCell", parent=body, fontSize=7.5, leading=9)
    cell_bold = ParagraphStyle("TorionCellBold", parent=cell, fontName=bold)

    story = [Paragraph(_escape(summary["title"]), title)]
    period = summary.get("period", {})
    from_date = period.get("from") or "-"
    to_date = period.get("to") or "-"
    story.append(
        Paragraph(
            f"\u041f\u0435\u0440\u0438\u043e\u0434: {_escape(from_date)} - {_escape(to_date)}",
            body,
        )
    )
    story.append(
        Paragraph(
            "\u0414\u0430\u043d\u043d\u044b\u0435: \u0438\u0441\u043a\u0443\u0441\u0441\u0442\u0432\u0435\u043d\u043d\u044b\u0435 \u0441\u0438\u043d\u0442\u0435\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u0434\u043b\u044f \u0440\u0430\u0437\u0440\u0430\u0431\u043e\u0442\u043a\u0438",
            small,
        )
    )
    story.append(Spacer(1, 5 * mm))
    story.append(
        Paragraph(
            "\u041f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u044f",
            heading,
        )
    )

    rows = [
        [
            Paragraph(_escape(value), cell_bold)
            for value in (
                "\u0414\u0430\u0442\u0430",
                "\u0410\u043d\u0430\u043b\u0438\u0442",
                "\u041c\u0430\u0442\u0440\u0438\u0446\u0430",
                "\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435",
                "\u0415\u0434\u0438\u043d\u0438\u0446\u0430",
                "\u0421\u0442\u0430\u0442\u0443\u0441",
            )
        ]
    ]
    for fact in summary.get("facts", []):
        rows.append(
            [
                Paragraph(_escape(str(fact[key])), cell)
                for key in (
                    "observed_at",
                    "analyte",
                    "matrix",
                    "value",
                    "unit",
                    "method_status",
                )
            ]
        )
    if len(rows) == 1:
        rows.append(
            [
                Paragraph(
                    "\u041d\u0435\0442 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\0436\u0434\u0451\u043d\u043d\u044b\u0445 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0439",
                    cell,
                )
            ]
            + [""] * 5
        )
    table = Table(
        rows,
        colWidths=[22 * mm, 34 * mm, 27 * mm, 21 * mm, 21 * mm, 35 * mm],
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEAF5")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9AAAB5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)
    if summary.get("unverified_count"):
        story.append(
            Paragraph(
                f"\u041d\u0435\u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d\u043d\u044b\u0445 \u0437\u0430\u043f\u0438\u0441\u0435\u0439 \u0438\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u043e: {summary['unverified_count']}",
                body,
            )
        )
    story.append(
        Paragraph(
            "\u041e\u0433\u0440\u0430\u043d\u0438\u0447\u0435\u043d\u0438\u044f",
            heading,
        )
    )
    for limitation in summary.get("limitations", []):
        story.append(Paragraph(f"- {_escape(limitation)}", body))
    story.append(
        Paragraph(
            "\u0412\u0430\u0436\u043d\u044b\u0435 \u0444\u043b\u0430\u0433\u0438: \u043d\u0435 \u0437\u0430\u0434\u0430\043d\u044b. \u041d\u0435\u0434\u043e\u0441\u0442\u0430\u044e\u0449\u0438\u0435 \u0441\u0432\u0435\u0434\u0435\u043d\u0438\u044f \u043d\u0435 \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0438\u0440\u0443\u044e\u0442\u0441\u044f.",
            body,
        )
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=str(summary["title"]),
    )
    doc.build(story)
    return output_path


def _register_fonts() -> tuple[str, str]:
    regular_path = (
        os.environ.get("TORION_FONT_PATH") or "C:\\Windows\\Fonts\\NotoSans-Regular.ttf"
    )
    bold_path = (
        os.environ.get("TORION_FONT_BOLD_PATH")
        or "C:\\Windows\\Fonts\\NotoSans-Bold.ttf"
    )
    if not Path(regular_path).exists() or not Path(bold_path).exists():
        raise RuntimeError("Cyrillic font files are required for PDF export")
    regular_name = "TorionNotoSans"
    bold_name = "TorionNotoSansBold"
    if regular_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(regular_name, regular_path))
    if bold_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(bold_name, bold_path))
    return regular_name, bold_name


def _escape(value: str) -> str:
    value = value.replace("#", "н")
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

"""Owned-data exports. No spreadsheet formulas, HTML execution or remote fetching."""

import csv
import io
import json
import re

from fastapi import Response


def flat_rows(data, prefix=""):
    if isinstance(data, dict):
        for key, value in data.items():
            yield from flat_rows(value, f"{prefix}.{key}".lstrip("."))
    elif isinstance(data, list):
        for index, value in enumerate(data):
            yield from flat_rows(value, f"{prefix}[{index}]")
    else:
        yield prefix, data


def csv_bytes(data):
    output = io.StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)
    writer.writerow(["Field", "Value"])
    for key, value in flat_rows(data):
        cells = []
        for cell in (key, value):
            if isinstance(cell, (int, float)) and not isinstance(cell, bool):
                cells.append(cell)
            else:
                text = "" if cell is None else str(cell)
                cells.append("'" + text if re.match(r"^[\s\x00-\x1f]*[=+\-@]", text) else text)
        writer.writerow(cells)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def pdf_bytes(data):
    from pathlib import Path
    from xml.sax.saxutils import escape

    import reportlab
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    # Vera ships with ReportLab, so exports do not depend on host fonts or remote
    # downloads. Preserve unsupported glyphs as code-point escapes, not black boxes.
    font_name = "SmartStockVera"
    if font_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont(font_name, str(Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"))
        )
    glyphs = pdfmetrics.getFont(font_name).face.charToGlyph

    def printable(value):
        text = str(value).replace("₹", "INR ")
        return "".join(
            character
            if ord(character) in glyphs or character in "\n\r\t"
            else f"\\u{ord(character):04x}"
            if ord(character) <= 0xFFFF
            else f"\\U{ord(character):08x}"
            for character in text
        )

    output = io.BytesIO()
    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = font_name
    styles["Title"].fontName = font_name
    rows = list(flat_rows(data))

    def priority(item):
        key = item[0].lower()
        return (
            0
            if any(
                word in key
                for word in [
                    "notice",
                    "methodology",
                    "source",
                    "status",
                    "assumptions",
                    "requested_period",
                    "schema",
                ]
            )
            else 1
            if any(word in key for word in ["metrics", "comparison", "strategy", "name", "notes"])
            else 2
        )

    rows.sort(key=priority)
    total_rows = len(rows)
    rows = rows[:1500]
    story = [
        Paragraph("SmartStock private research export", styles["Title"]),
        Paragraph(
            "Source statuses and methodology form part of this report. User notes are not verified facts. Historical simulation is not a forecast.",
            styles["BodyText"],
        ),
        Paragraph(
            "Glyphs unavailable in the embedded font use lossless Unicode code-point escapes. JSON/CSV retain the full original Unicode text.",
            styles["BodyText"],
        ),
        Spacer(1, 12),
    ]
    if total_rows > len(rows):
        story.append(
            Paragraph(
                f"Bounded PDF summary: {len(rows)} of {total_rows} scalar fields. Source, methodology and metrics take priority. Export JSON or CSV for the complete saved record.",
                styles["BodyText"],
            )
        )
    for key, value in rows:
        text = printable(value if value is not None else "Unavailable")
        # Escape report/user text: ReportLab's Paragraph accepts a markup subset.
        story.append(Paragraph(escape(printable(key)) + ": " + escape(text), styles["BodyText"]))
        story.append(Spacer(1, 4))
    SimpleDocTemplate(output, title="SmartStock research", author="SmartStock").build(story)
    return output.getvalue()


def export_response(data, format, filename):
    payload, media = (
        (pdf_bytes(data), "application/pdf")
        if format == "pdf"
        else (csv_bytes(data), "text/csv; charset=utf-8")
        if format == "csv"
        else (
            json.dumps(data, ensure_ascii=False, indent=2, default=str).encode(),
            "application/json",
        )
    )
    return Response(
        payload,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.{format}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )

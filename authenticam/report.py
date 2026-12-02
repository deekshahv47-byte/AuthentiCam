from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from xml.sax.saxutils import escape


def create_pdf_report(result: dict) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("AuthentiCam — Media Forensics Screening Report", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Screening result only. This report does not prove authenticity, manipulation or AI generation.", styles["BodyText"]),
        Spacer(1, 12),
    ]
    summary = [
        ["File", escape(str(result["filename"]))],
        ["SHA-256", escape(str(result["sha256"]))],
        ["Format", result["image_format"]],
        ["Dimensions", f'{result["width"]} × {result["height"]}'],
        ["Review priority", result["review_priority"]],
        ["Review score", f'{result["review_score"]}/100 (heuristic triage score, not probability)'],
    ]
    table = Table(summary, colWidths=[120, 390])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E9EEF7")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 16))
    ai = result.get("deepfake_model", {})
    story.append(Paragraph("Face deepfake model", styles["Heading2"]))
    if ai.get("status") == "ANALYZED":
        story.append(Paragraph(
            f'Model: {escape(str(ai.get("model_id")))} · Revision: {escape(str(ai.get("model_revision")))}<br/>'
            f'Result: {escape(str(ai.get("prediction")))} · Mean fake-class score: {escape(str(ai.get("image_fake_score")))} · '
            f'Faces: {ai.get("face_count")}', styles["BodyText"]))
        story.append(Paragraph(ai.get("score_interpretation", ""), styles["BodyText"]))
    else:
        story.append(Paragraph(f'Status: {ai.get("status", "not run")}. {ai.get("notice", ai.get("error", ""))}', styles["BodyText"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Findings", styles["Heading2"]))
    for finding in result["findings"]:
        story.append(Paragraph(f'<b>{finding["name"]} — {finding["status"]}</b>', styles["BodyText"]))
        story.append(Paragraph(f'{escape(str(finding["explanation"]))} Value: {escape(str(finding["value"]))}', styles["BodyText"]))
        story.append(Spacer(1, 8))
    story.append(Spacer(1, 10))
    story.append(Paragraph(escape(str(result["disclaimer"])), styles["Italic"]))
    doc.build(story)
    return buffer.getvalue()

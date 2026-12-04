
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
       Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


def safe(value, default="Not available"):
    if value is None or value == "":
        return default
    return str(value)


def para(value, style):
    return Paragraph(escape(safe(value)), style)


def make_table(rows, widths, repeat_rows=0):
    table = Table(
        rows,
        colWidths=widths,
        repeatRows=repeat_rows,
        hAlign="LEFT",
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#17243A")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def create_pdf_report(result: dict) -> bytes:
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportSmall",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        alignment=TA_LEFT,
    ))

    styles.add(ParagraphStyle(
        name="ReportHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=10,
        spaceAfter=7,
    ))

    small = styles["ReportSmall"]
    story = []

    video = result.get("video_analysis")
    is_video = isinstance(video, dict)

    story.append(Paragraph(
        "AuthentiCam - Media Forensics Screening Report",
        styles["Title"],
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "Screening result only. This report does not prove authenticity, "
        "manipulation, or AI generation.",
        styles["BodyText"],
    ))
    story.append(Spacer(1, 12))

    # Common investigation information
    summary = [
        ["Field", "Value"],
        ["Media type", "Video" if is_video else "Image"],
        ["File", safe(result.get("filename"))],
        ["SHA-256", safe(result.get("sha256"))],
        ["Review priority", safe(result.get("review_priority"))],
        [
            "Review score",
            f'{safe(result.get("review_score"))}/100 '
            "(heuristic triage score, not probability)",
        ],
    ]

    if is_video:
        width = video.get("width")
        height = video.get("height")
        dimensions = (
            f"{width} x {height}"
            if width is not None and height is not None
            else "Not available"
        )

        summary.extend([
            ["Container format", safe(video.get("container_format"))],
            ["Duration (seconds)", safe(video.get("duration_seconds"))],
            ["Frame rate (FPS)", safe(video.get("fps"))],
            ["Dimensions", dimensions],
            ["Total frames reported", safe(video.get("total_frames_reported"))],
            ["Sampled frames", safe(video.get("sampled_frames"))],
            ["Frames with faces", safe(video.get("frames_with_faces"))],
            ["Mean frame fake score", safe(video.get("mean_frame_fake_score"))],
            ["Maximum frame fake score", safe(video.get("maximum_frame_fake_score"))],
            ["Screening label", safe(video.get("screening_label"))],
        ])
    else:
        summary.extend([
            ["Image format", safe(result.get("image_format"))],
            [
                "Dimensions",
                (
                    f'{result.get("width")} x {result.get("height")}'
                    if result.get("width") is not None
                    and result.get("height") is not None
                    else "Not available"
                ),
            ],
        ])

    story.append(Paragraph("Investigation Summary", styles["ReportHeading"]))

    summary_rows = [
        [para(cell, small) for cell in row]
        for row in summary
    ]

    story.append(make_table(
        summary_rows,
        [48 * mm, 126 * mm],
        repeat_rows=1,
    ))
    story.append(Spacer(1, 12))

    if is_video:
        model_id = video.get("model_id")
        revision = video.get("model_revision")

        story.append(Paragraph(
            "Video Model Screening",
            styles["ReportHeading"],
        ))

        model_rows = [
            ["Field", "Value"],
            ["Model", safe(model_id)],
            ["Revision", safe(revision)],
            ["Status", safe(video.get("status"))],
            ["Screening label", safe(video.get("screening_label"))],
        ]

        story.append(make_table(
            [[para(cell, small) for cell in row] for row in model_rows],
            [48 * mm, 126 * mm],
            repeat_rows=1,
        ))
        story.append(Spacer(1, 12))

        # One continuous table for all sampled frames.
        story.append(PageBreak())
        story.append(Paragraph(
            "Sampled Frame Results",
            styles["ReportHeading"],
        ))

        frames = video.get("frames") or video.get("frame_results") or []

        frame_rows = [[
            "Frame",
            "Timestamp (s)",
            "Faces",
            "Fake score",
            "Result",
        ]]

        for frame in frames:
            frame_rows.append([
                safe(frame.get("frame_index", frame.get("index"))),
                safe(frame.get(
                    "timestamp_seconds",
                    frame.get("timestamp"),
                )),
                safe(frame.get("face_count")),
                safe(frame.get("fake_score")),
                safe(frame.get("prediction", frame.get("label"))),
            ])

        story.append(make_table(
            [[para(cell, small) for cell in row] for row in frame_rows],
            [22 * mm, 32 * mm, 20 * mm, 30 * mm, 70 * mm],
            repeat_rows=1,
        ))

        notice = video.get("notice") or result.get("disclaimer")

    else:
        ai = result.get("deepfake_model") or {}

        story.append(Paragraph(
            "Face Deepfake Model",
            styles["ReportHeading"],
        ))

        if ai.get("status") == "ANALYZED":
            ai_text = (
                f'Model: {safe(ai.get("model_id"))}<br/>'
                f'Revision: {safe(ai.get("model_revision"))}<br/>'
                f'Result: {safe(ai.get("prediction"))}<br/>'
                f'Mean fake-class score: {safe(ai.get("image_fake_score"))}<br/>'
                f'Faces: {safe(ai.get("face_count"))}'
            )
            story.append(Paragraph(ai_text, small))

            interpretation = ai.get("score_interpretation")
            if interpretation:
                story.append(Spacer(1, 5))
                story.append(para(interpretation, small))
        else:
            story.append(para(
                f'Status: {ai.get("status", "Not run")}. '
                f'{ai.get("notice", ai.get("error", ""))}',
                small,
            ))

        findings = result.get("findings") or []

        story.append(Paragraph("Findings", styles["ReportHeading"]))

        if findings:
            finding_rows = [["Finding", "Status", "Explanation", "Value"]]

            for finding in findings:
                finding_rows.append([
                    safe(finding.get("name")),
                    safe(finding.get("status")),
                    safe(finding.get("explanation")),
                    safe(finding.get("value")),
                ])

            story.append(make_table(
                [[para(cell, small) for cell in row] for row in finding_rows],
                [32 * mm, 24 * mm, 83 * mm, 35 * mm],
                repeat_rows=1,
            ))
        else:
            story.append(para("No findings available.", small))

        notice = result.get("disclaimer")

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Important Limitations",
        styles["ReportHeading"],
    ))

    limitation = safe(notice, "Research screening only.")

    if not is_video:
        limitation += (
            " Model scores are uncalibrated screening signals, not "
            "probabilities. Results do not establish that media is "
            "authentic, manipulated, or AI-generated."
        )

    story.append(para(limitation, small))
    story.append(Spacer(1, 12))

    story.append(Paragraph(
        "Generated by AuthentiCam. For research and screening purposes only.",
        styles["Italic"],
    ))

    doc.build(story)
    return buffer.getvalue()

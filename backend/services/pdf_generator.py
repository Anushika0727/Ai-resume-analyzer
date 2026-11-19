"""PDF report generation service using ReportLab."""
import io
from datetime import datetime
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(analysis: Dict[str, Any]) -> bytes:
    """Generate a clean, styled PDF report for an analysis result."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    # Custom color palette matching the SaaS UI
    brand_dark = colors.HexColor("#2a1b73")
    brand_primary = colors.HexColor("#5833c9")
    text_dark = colors.HexColor("#1c1a3a")
    text_muted = colors.HexColor("#6b6a85")
    bg_light = colors.HexColor("#f6f6fb")
    color_green = colors.HexColor("#12744a")
    bg_green = colors.HexColor("#e7f7ee")
    color_red = colors.HexColor("#b42323")
    bg_red = colors.HexColor("#fdeaea")
    color_blue = colors.HexColor("#1d5bbf")
    bg_blue = colors.HexColor("#e6f0fe")
    border_line = colors.HexColor("#e6e5f2")

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=brand_dark,
    )
    subtitle_style = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=text_muted,
    )
    h2_style = ParagraphStyle(
        "H2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=brand_dark,
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=text_dark,
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=text_dark,
        leftIndent=12,
        firstLineIndent=-8,
    )
    badge_style = ParagraphStyle(
        "Badge",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
    )

    story = []

    # 1. Header Banner
    header_table = Table(
        [
            [
                Paragraph("<b>SkillScope</b> | AI Resume–Job Skill Gap Analyzer", title_style),
                Paragraph(f"Generated: {datetime.now().strftime('%b %d, %Y')}", ParagraphStyle("Date", parent=subtitle_style, alignment=2)),
            ]
        ],
        colWidths=[400, 140],
    )
    header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story.append(header_table)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=brand_primary, spaceBefore=0, spaceAfter=12))

    # 2. Metadata Block
    job_title = analysis.get("job_title", "Untitled Role")
    company = analysis.get("company", "Not specified")
    resume_file = analysis.get("resume_filename", "resume")
    meta_data = [
        [
            Paragraph(f"<b>Target Role:</b> {job_title}", body_style),
            Paragraph(f"<b>Company:</b> {company}", body_style),
            Paragraph(f"<b>Resume File:</b> {resume_file}", body_style),
        ]
    ]
    meta_table = Table(meta_data, colWidths=[200, 170, 170])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_light),
                ("BOX", (0, 0), (-1, -1), 0.5, border_line),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 14))

    # 3. Key Metrics Cards
    overall_score = analysis.get("overall_score", 0.0)
    skill_score = analysis.get("skill_match_score", 0.0)
    sim_score = analysis.get("similarity_score", 0.0)

    score_card_data = [
        [
            Paragraph(
                f"<font size=20 color='#5833c9'><b>{overall_score:.0f}%</b></font><br/><font size=8 color='#6b6a85'><b>OVERALL COMPATIBILITY</b><br/>Weighted blend of skills & text</font>",
                ParagraphStyle("C1", parent=body_style, alignment=1),
            ),
            Paragraph(
                f"<font size=20 color='#12744a'><b>{skill_score:.0f}%</b></font><br/><font size=8 color='#6b6a85'><b>SKILL MATCH RATE</b><br/>{len(analysis.get('matching_skills', []))} matched skills</font>",
                ParagraphStyle("C2", parent=body_style, alignment=1),
            ),
            Paragraph(
                f"<font size=20 color='#1d5bbf'><b>{sim_score:.1f}%</b></font><br/><font size=8 color='#6b6a85'><b>TEXT SIMILARITY</b><br/>TF-IDF Cosine similarity</font>",
                ParagraphStyle("C3", parent=body_style, alignment=1),
            ),
        ]
    ]
    score_table = Table(score_card_data, colWidths=[180, 180, 180])
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BOX", (0, 0), (0, 0), 1, brand_primary),
                ("BOX", (1, 0), (1, 0), 1, color_green),
                ("BOX", (2, 0), (2, 0), 1, color_blue),
                ("PADDING", (0, 0), (-1, -1), 10),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(score_table)
    story.append(Spacer(1, 14))

    # 4. Skill Breakdown Section
    story.append(Paragraph("Skill Gap Breakdown", h2_style))
    matching_text = ", ".join(analysis.get("matching_skills", [])) or "None identified"
    missing_text = ", ".join(analysis.get("missing_skills", [])) or "None identified (full match)"
    additional_text = ", ".join(analysis.get("additional_skills", [])) or "None identified"

    skill_rows = [
        [
            Paragraph("<b>Matching Skills</b>", ParagraphStyle("M1", parent=badge_style, textColor=color_green)),
            Paragraph(f"<font color='#12744a'>{matching_text}</font>", body_style),
        ],
        [
            Paragraph("<b>Missing Skills</b>", ParagraphStyle("M2", parent=badge_style, textColor=color_red)),
            Paragraph(f"<font color='#b42323'>{missing_text}</font>", body_style),
        ],
        [
            Paragraph("<b>Additional Skills</b>", ParagraphStyle("M3", parent=badge_style, textColor=color_blue)),
            Paragraph(f"<font color='#1d5bbf'>{additional_text}</font>", body_style),
        ],
    ]
    skill_table = Table(skill_rows, colWidths=[110, 430])
    skill_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), bg_green),
                ("BACKGROUND", (0, 1), (0, 1), bg_red),
                ("BACKGROUND", (0, 2), (0, 2), bg_blue),
                ("GRID", (0, 0), (-1, -1), 0.5, border_line),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(skill_table)
    story.append(Spacer(1, 14))

    # 5. Strengths & Suggestions (Side by side)
    strengths_paragraphs = [Paragraph(f"• {s}", bullet_style) for s in analysis.get("strengths", [])]
    suggestions_paragraphs = [Paragraph(f"• {s}", bullet_style) for s in analysis.get("suggestions", [])]

    recs_table = Table(
        [
            [
                Paragraph("<b>Resume Strengths</b>", h2_style),
                Paragraph("<b>Improvement Recommendations</b>", h2_style),
            ],
            [
                strengths_paragraphs or Paragraph("No specific strengths noted.", body_style),
                suggestions_paragraphs or Paragraph("No specific suggestions noted.", body_style),
            ],
        ],
        colWidths=[270, 270],
    )
    recs_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_light),
                ("BOX", (0, 0), (-1, -1), 0.5, border_line),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(KeepTogether(recs_table))
    story.append(Spacer(1, 14))

    # 6. Personalized Learning Roadmap
    roadmap = analysis.get("roadmap", [])
    if roadmap:
        story.append(Paragraph("Personalized Learning Roadmap", h2_style))
        roadmap_rows = [
            [
                Paragraph("<b>Skill</b>", ParagraphStyle("H", parent=body_style, textColor=colors.white)),
                Paragraph("<b>Priority</b>", ParagraphStyle("H", parent=body_style, textColor=colors.white)),
                Paragraph("<b>Core Topics</b>", ParagraphStyle("H", parent=body_style, textColor=colors.white)),
                Paragraph("<b>Recommended Resources</b>", ParagraphStyle("H", parent=body_style, textColor=colors.white)),
                Paragraph("<b>Est. Time</b>", ParagraphStyle("H", parent=body_style, textColor=colors.white)),
            ]
        ]

        for item in roadmap[:8]:  # Top 8 items for clean layout
            topics = "<br/>".join([f"• {t}" for t in item.get("topics", [])[:3]])
            res_list = [f"{r.get('title')} ({r.get('provider')})" if r.get('provider') else r.get('title') for r in item.get("resources", [])[:2]]
            resources = "<br/>".join(res_list) or "Official documentation"
            p = item.get("priority", "medium").upper()
            p_color = "#b42323" if p == "HIGH" else ("#b45309" if p == "MEDIUM" else "#1d5bbf")

            roadmap_rows.append(
                [
                    Paragraph(f"<b>{item.get('skill')}</b>", body_style),
                    Paragraph(f"<font color='{p_color}'><b>{p}</b></font>", badge_style),
                    Paragraph(topics, ParagraphStyle("T", parent=body_style, fontSize=8, leading=10)),
                    Paragraph(resources, ParagraphStyle("R", parent=body_style, fontSize=8, leading=10)),
                    Paragraph(item.get("duration", "2 weeks"), ParagraphStyle("D", parent=body_style, fontSize=8, leading=10)),
                ]
            )

        roadmap_table = Table(roadmap_rows, colWidths=[90, 60, 180, 150, 60])
        roadmap_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), brand_dark),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_line),
                    ("PADDING", (0, 0), (-1, -1), 5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(KeepTogether(roadmap_table))

    # Build PDF
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

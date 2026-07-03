"""PDF generation for AI Dating Coach reports (standard & premium) with branding."""
from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

pdfmetrics.registerFont(TTFont("DejaVu", FONT_REGULAR))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONT_BOLD))

BG = HexColor("#0f1117")
CARD_LIGHT = HexColor("#222636")
TEXT = HexColor("#ffffff")
MUTED = HexColor("#a8adbd")
PINK = HexColor("#ff4458")
RED = HexColor("#fd267a")
ORANGE = HexColor("#ff6036")
GREEN = HexColor("#32d583")
YELLOW = HexColor("#fdb022")


def _on_page(canvas: Canvas, doc):
    canvas.saveState()
    w, h = A4

    canvas.setFillColor(BG)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)

    band_h = 14 * mm
    canvas.setFillColor(PINK)
    canvas.rect(0, h - band_h, w / 3, band_h, fill=1, stroke=0)
    canvas.setFillColor(RED)
    canvas.rect(w / 3, h - band_h, w / 3, band_h, fill=1, stroke=0)
    canvas.setFillColor(ORANGE)
    canvas.rect(2 * w / 3, h - band_h, w / 3, band_h, fill=1, stroke=0)

    canvas.setFillColor(white)
    canvas.setFont("DejaVu-Bold", 11)
    canvas.drawString(15 * mm, h - 9 * mm, "AI Dating Coach")
    canvas.setFont("DejaVu", 8)
    canvas.drawRightString(w - 15 * mm, h - 9 * mm, datetime.utcnow().strftime("%Y-%m-%d"))

    canvas.setFillColor(MUTED)
    canvas.setFont("DejaVu", 7)
    canvas.drawString(15 * mm, 10 * mm, "Raport prywatny — nie udostępniaj publicznie.")
    canvas.drawRightString(w - 15 * mm, 10 * mm, f"Strona {doc.page}")

    canvas.restoreState()


def _styles():
    base = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="DejaVu-Bold",
            fontSize=22, leading=26, textColor=TEXT, spaceAfter=8
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="DejaVu-Bold",
            fontSize=14, leading=18, textColor=PINK, spaceBefore=10, spaceAfter=4
        ),
        "h3": ParagraphStyle(
            "h3", parent=base["Heading3"], fontName="DejaVu-Bold",
            fontSize=11, leading=14, textColor=TEXT, spaceBefore=6, spaceAfter=2
        ),
        "body": ParagraphStyle(
            "body", parent=base["BodyText"], fontName="DejaVu",
            fontSize=10, leading=14, textColor=TEXT, spaceAfter=4
        ),
        "muted": ParagraphStyle(
            "muted", parent=base["BodyText"], fontName="DejaVu",
            fontSize=9, leading=12, textColor=MUTED, spaceAfter=4
        ),
        "score": ParagraphStyle(
            "score", parent=base["BodyText"], fontName="DejaVu-Bold",
            fontSize=10, leading=12, textColor=TEXT
        ),
        "good": ParagraphStyle(
            "good", parent=base["BodyText"], fontName="DejaVu",
            fontSize=10, leading=13, textColor=GREEN
        ),
        "bad": ParagraphStyle(
            "bad", parent=base["BodyText"], fontName="DejaVu",
            fontSize=10, leading=13, textColor=RED
        ),
    }


def _score_row(label, value, S, invert=False):
    v = max(0, min(100, int(value or 0)))
    eff = 100 - v if invert else v
    color = GREEN if eff >= 70 else (YELLOW if eff >= 45 else RED)

    bar_w = 80 * mm
    bar_h = 4 * mm

    table = Table(
        [[Paragraph(label, S["body"]), Paragraph(f"<b>{v}</b>", S["score"])]],
        colWidths=[120 * mm, 20 * mm],
    )
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
    ]))

    bar = Table(
        [[" ", " "]],
        colWidths=[
            bar_w * v / 100.0 if v > 0 else 0.01 * mm,
            bar_w * (100 - v) / 100.0,
        ],
        rowHeights=[bar_h],
    )
    bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), color),
        ("BACKGROUND", (1, 0), (1, 0), CARD_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0, CARD_LIGHT),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    return [table, bar, Spacer(1, 3 * mm)]


def _list(items, style):
    out = []
    for it in items or []:
        out.append(Paragraph(f"&bull;&nbsp; {it}", style))
    if not items:
        out.append(Paragraph("—", style))
    return out


def _hr():
    t = Table([[""]], colWidths=[180 * mm], rowHeights=[0.5])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, CARD_LIGHT),
    ]))
    return [Spacer(1, 4 * mm), t, Spacer(1, 4 * mm)]


SCORE_LABELS_PL = {
    "response_chance": "Szansa odpowiedzi",
    "interest": "Zainteresowanie",
    "meeting_chance": "Szansa spotkania",
    "chemistry": "Chemia",
    "ghosting_risk": "Ryzyko urwania",
    "profile_strength": "Siła profilu",
    "photo_quality": "Jakość zdjęć",
    "bio_quality": "Jakość opisu",
}

SCORE_LABELS_EN = {
    "response_chance": "Response chance",
    "interest": "Interest",
    "meeting_chance": "Meeting chance",
    "chemistry": "Chemistry",
    "ghosting_risk": "Ghosting risk",
    "profile_strength": "Profile strength",
    "photo_quality": "Photo quality",
    "bio_quality": "Bio quality",
}


def render_standard_pdf(doc_data: dict) -> bytes:
    r = doc_data.get("report", {}) or {}
    lang = doc_data.get("language", "pl")
    labels = SCORE_LABELS_PL if lang == "pl" else SCORE_LABELS_EN
    S = _styles()

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
    )

    story = []

    story.append(Paragraph(r.get("title", "Raport"), S["h1"]))
    story.append(Paragraph(
        f"{doc_data.get('mode','')} &nbsp;&middot;&nbsp; "
        f"{doc_data.get('contact_name','')} &nbsp;&middot;&nbsp; "
        f"<b>Score {doc_data.get('overall_score', 0)}</b>",
        S["muted"],
    ))

    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(r.get("summary", ""), S["body"]))

    story += _hr()
    story.append(Paragraph("Scores" if lang == "en" else "Wyniki", S["h2"]))

    scores = r.get("scores", {}) or {}
    for key, label in labels.items():
        story += _score_row(label, scores.get(key, 0), S, invert=(key == "ghosting_risk"))

    story += _hr()
    story.append(Paragraph("Positive signals" if lang == "en" else "Pozytywne sygnały", S["h2"]))
    story += _list(r.get("positive_signals", []), S["good"])

    story.append(Paragraph("Negative signals" if lang == "en" else "Negatywne sygnały", S["h2"]))
    story += _list(r.get("negative_signals", []), S["bad"])

    story += _hr()
    story.append(Paragraph("Diagnosis" if lang == "en" else "Diagnoza", S["h2"]))
    story.append(Paragraph(r.get("diagnosis", "—"), S["body"]))

    story.append(Paragraph("Next step" if lang == "en" else "Następny krok", S["h2"]))
    story.append(Paragraph(r.get("next_step", "—"), S["body"]))

    story += _hr()
    story.append(Paragraph("Message suggestions" if lang == "en" else "Propozycje wiadomości", S["h2"]))

    msgs = r.get("message_suggestions", {}) or {}
    msg_labels = {
        "safe": "Safe" if lang == "en" else "Bezpieczna",
        "casual": "Casual" if lang == "en" else "Luźna",
        "flirty": "Flirty" if lang == "en" else "Flirtująca",
        "specific": "Specific" if lang == "en" else "Konkretna",
    }

    for k in ("safe", "casual", "flirty", "specific"):
        story.append(Paragraph(msg_labels[k], S["h3"]))
        story.append(Paragraph(msgs.get(k, "—"), S["body"]))

    story += _hr()
    story.append(Paragraph("What not to do" if lang == "en" else "Czego nie robić", S["h2"]))
    story += _list(r.get("donts", []), S["bad"])

    story.append(Paragraph("Profile tips" if lang == "en" else "Sugestie poprawy profilu", S["h2"]))
    story += _list(r.get("profile_tips", []), S["body"])

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    buf.seek(0)
    return buf.read()


def render_premium_pdf(doc_data: dict) -> bytes:
    r = doc_data.get("report", {}) or {}
    lang = doc_data.get("language", "pl")
    S = _styles()

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
    )

    story = []

    story.append(Paragraph("PREMIUM", S["muted"]))
    story.append(Paragraph(r.get("title", "Premium Deep Profile"), S["h1"]))
    story.append(Paragraph(
        f"{doc_data.get('mode','')} &nbsp;&middot;&nbsp; {doc_data.get('contact_name','')}",
        S["muted"],
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(r.get("summary", ""), S["body"]))

    tags = r.get("tags", []) or []
    if tags:
        story.append(Paragraph("Tagi: " + " &nbsp;&middot;&nbsp; ".join(tags), S["muted"]))

    story += _hr()

    p = r.get("personality", {}) or {}
    story.append(Paragraph("Personality" if lang == "en" else "Osobowość", S["h2"]))
    story.append(Paragraph(f"<b>MBTI:</b> {p.get('mbti_guess','—')}", S["body"]))
    story.append(Paragraph(f"<b>Love language:</b> {p.get('love_language','—')}", S["body"]))
    story.append(Paragraph(f"<b>Communication:</b> {p.get('communication_style','—')}", S["body"]))
    story.append(Paragraph(p.get("description", "—"), S["body"]))

    bf = p.get("big_five", {}) or {}
    story.append(Paragraph("Big Five", S["h3"]))
    for k in ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"):
        story += _score_row(k.capitalize(), bf.get(k, 0), S)

    vals = p.get("core_values", []) or []
    if vals:
        story.append(Paragraph("Core values: " + ", ".join(vals), S["muted"]))

    story += _hr()

    a = r.get("attachment_style", {}) or {}
    story.append(Paragraph("Attachment style" if lang == "en" else "Styl przywiązania", S["h2"]))
    story.append(Paragraph(
        f"<b>{a.get('type','—').upper()}</b> &nbsp;&middot;&nbsp; "
        f"confidence {a.get('confidence',0)}%",
        S["body"],
    ))
    story.append(Paragraph(f"<b>Evidence:</b> {a.get('evidence','—')}", S["body"]))
    story.append(Paragraph(f"<b>Implications:</b> {a.get('implications','—')}", S["body"]))

    story += _hr()
    story.append(Paragraph("Green flags", S["h2"]))
    story += _list(r.get("green_flags", []), S["good"])

    story.append(Paragraph("Red flags", S["h2"]))
    story += _list(r.get("red_flags", []), S["bad"])

    story += _hr()

    c = r.get("compatibility", {}) or {}
    story.append(Paragraph("Compatibility" if lang == "en" else "Kompatybilność", S["h2"]))
    story.append(Paragraph(f"<b>Score:</b> {c.get('score', 0)}/100", S["body"]))
    story.append(Paragraph(c.get("verdict", "—"), S["body"]))

    story.append(Paragraph("Strengths", S["h3"]))
    story += _list(c.get("strengths", []), S["good"])

    story.append(Paragraph("Friction points", S["h3"]))
    story += _list(c.get("friction_points", []), S["bad"])

    story += _hr()

    lt = r.get("long_term_prediction", {}) or {}
    story.append(Paragraph("Long-term prediction" if lang == "en" else "Predykcja długoterminowa", S["h2"]))
    story += _score_row("Relationship potential", lt.get("relationship_potential", 0), S)
    story += _score_row("Short fling likelihood", lt.get("short_fling_likelihood", 0), S)
    story += _score_row("Ghost risk", lt.get("ghost_risk", 0), S, invert=True)
    story.append(Paragraph(lt.get("reasoning", "—"), S["body"]))
    story.append(Paragraph(f"<b>Timeline:</b> {lt.get('timeline','—')}", S["muted"]))

    story += _hr()

    s = r.get("approach_strategy", {}) or {}
    story.append(Paragraph("Approach strategy" if lang == "en" else "Strategia podejścia", S["h2"]))
    story.append(Paragraph(f"<b>Opener:</b> {s.get('opener_message','—')}", S["body"]))
    story.append(Paragraph(f"<b>First date idea:</b> {s.get('first_date_idea','—')}", S["body"]))
    story.append(Paragraph(f"<b>Pace:</b> {s.get('pace','—')}", S["body"]))

    story.append(Paragraph("Topics to explore", S["h3"]))
    story += _list(s.get("topics_to_explore", []), S["good"])

    story.append(Paragraph("Topics to avoid", S["h3"]))
    story += _list(s.get("topics_to_avoid", []), S["bad"])

    story.append(Paragraph("Milestones", S["h3"]))
    story += _list(s.get("milestones", []), S["body"])

    story += _hr()

    story.append(Paragraph("Diagnosis" if lang == "en" else "Diagnoza", S["h2"]))
    story.append(Paragraph(r.get("diagnosis", "—"), S["body"]))

    story.append(Paragraph("Final recommendation" if lang == "en" else "Rekomendacja końcowa", S["h2"]))
    story.append(Paragraph(r.get("final_recommendation", "—"), S["body"]))

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    buf.seek(0)
    return buf.read()
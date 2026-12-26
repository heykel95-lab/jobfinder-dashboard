"""The cover letter: your own template, filled in for one job, as text and as PDF."""
import datetime as dt
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

TEMPLATE = {
    "de": "Sehr geehrte Damen und Herren,\n\nhiermit bewerbe ich mich auf die Position {title} bei {company}.\n\n{skills}\n\n{start}\n\n"
          "Über eine Einladung zu einem persönlichen Gespräch freue ich mich.\n\nMit freundlichen Grüßen\n{name}",
    "en": "Dear Hiring Team,\n\nI am applying for the position {title} at {company}.\n\n{skills}\n\n{start}\n\n"
          "I look forward to hearing from you.\n\nKind regards\n{name}"}
# an internship or a dual study place is not a "position"
PLACE = {"de": ("auf die Position {title}", "auf Ihre Ausschreibung „{title}“"), "en": ("for the position {title}", "for your opening “{title}”")}
SKILLS = {"de": "Für diese Aufgabe bringe ich insbesondere mit: {}.", "en": "For this role I bring in particular: {}."}
START = {"de": "Mein frühester Eintrittstermin: {}.", "en": "My earliest start date: {}."}
MONTHS = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def name(p: dict) -> str:
    return f"{p['first_name']} {p['last_name']}".strip()


def subject(job: dict, p: dict, lang: str) -> str:
    return " ".join((("Application: " if lang == "en" else "Bewerbung als " if job.get("kind", "job") == "job" else "Bewerbung: ") + f"{job['title']} – {name(p)}").split())


def draft(job: dict, p: dict, lang: str) -> str:
    from . import match
    text = f"{job['title']} {job.get('description', '')}".casefold()
    skills = [s for s in p["skills"] if match.has(s, text)][:5]
    values = {"title": job["title"], "company": job["company"], "name": name(p), "skills": SKILLS[lang].format(", ".join(skills)) if skills else "",
              "start": START[lang].format(p["start"]) if p["start"] else ""}
    template = p[f"letter_{lang}"] or (TEMPLATE[lang] if job.get("kind", "job") == "job" else TEMPLATE[lang].replace(*PLACE[lang]))
    letter = re.sub(r"\{(\w+)\}", lambda m: values.get(m[1], m[0]), template)
    return re.sub(r"\n{3,}", "\n\n", letter).strip()


def _font() -> str:
    """A system font with all European letters; Helvetica only when none is found."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    if "Letter" in pdfmetrics.getRegisteredFontNames():
        return "Letter"
    for f in ("C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        if Path(f).exists():
            pdfmetrics.registerFont(TTFont("Letter", f))
            return "Letter"
    return "Helvetica"


def pdf(job: dict, p: dict, lang: str, text: str) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    font, out, day = _font(), io.BytesIO(), dt.date.today()
    S = lambda n, **kw: ParagraphStyle(n, fontName=font, **{"fontSize": 10.5, "leading": 14.5, "spaceAfter": 9, **kw})
    date = f"{day.day}. {MONTHS[day.month - 1]} {day.year}" if lang == "de" else day.strftime("%d %B %Y").lstrip("0")
    line = lambda t: escape(t).replace("\n", "<br/>")
    head = " | ".join(x for x in (p["address"].replace("\n", ", "), p["phone"], p["email"]) if x)
    story = [Paragraph(line(name(p)), S("name", fontSize=16, leading=20, spaceAfter=2)), Paragraph(line(head), S("head", fontSize=9, leading=12, spaceAfter=20)),
             Paragraph(line("\n".join(x for x in (job["company"], job.get("location")) if x)), S("to")), Paragraph(date, S("date", alignment=2)),
             Paragraph(line(subject(job, p, lang).rsplit(" – ", 1)[0]), S("subject", fontSize=11.5, spaceBefore=6, spaceAfter=12))]
    story += [Paragraph(line(x.strip()), S("text")) for x in text.split("\n\n") if x.strip()]
    SimpleDocTemplate(out, pagesize=A4, leftMargin=23 * mm, rightMargin=23 * mm, topMargin=18 * mm, bottomMargin=16 * mm,
                      title=subject(job, p, lang), author=name(p)).build(story + [Spacer(1, 1)])
    return out.getvalue()

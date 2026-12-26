"""How well a job fits: only from the words in your own profile, with the reasons shown."""
import re

FILLER = {"m", "w", "d", "f", "x", "in", "for", "of", "the", "and", "und", "für", "der", "die", "das", "im", "als"}


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[\w+#]+", (text or "").casefold()) if w not in FILLER]


def has(term: str, text: str) -> bool:
    """Longer terms also inside German compounds ("Projektleitung"); short ones only as a whole word."""
    term = term.casefold().strip()
    if not term:
        return False
    return term in text if len(term) > 4 else re.search(rf"(?<![\w+#]){re.escape(term)}(?![\w+#])", text) is not None


def score(job: dict, profile: dict) -> dict:
    title = (job.get("title") or "").casefold()
    text = f"{title} {job.get('description') or ''}".casefold()
    points, reasons = 0, []
    best, name = 0.0, ""
    for wanted in profile["titles"]:
        ws = words(wanted)
        share = sum(has(w, title) for w in ws) / len(ws) if ws else 0
        if share > best:
            best, name = share, wanted
    if best:
        points += round(65 * best)
        reasons.append(f"Title fits: {name}" if best == 1 else f"Title partly fits: {name}")
    elif job.get("field") in profile["titles"]:  # dual study places are often named after the degree, such as "BWL"
        points += 35
        reasons.append(f"Listed by the source for: {job['field']}")
    skills = [s for s in profile["skills"] if has(s, text)]
    if skills:
        points += min(35, 7 * len(skills))
        reasons.append("Your skills in the ad: " + ", ".join(skills[:8]))
    avoid = [a for a in profile["avoid"] if has(a, title)]
    if avoid:
        points -= 70
        reasons.append("You want to avoid: " + ", ".join(avoid))
    return {"score": max(0, min(100, points)), "reasons": reasons}


KINDS = ("job", "internship", "dual")
DUAL = re.compile(r"\bdual\w*\b.{0,25}studi|\bdual (study|degree)|\bduale[rs]? (bachelor|student)|verbundstudium|studium\s?plus|kooperative\w* .{0,12}studi|studium mit integrierter")
INTERNSHIP = re.compile(r"praktik(um|ant)|\binternships?\b|\binterns?\b")


def kind(title: str) -> str:
    """An internship, a dual study place (degree and work at a company, "Duales Studium") or a normal job."""
    t = title.casefold()
    return "dual" if DUAL.search(t) else "internship" if INTERNSHIP.search(t) else "job"


GERMAN = {"und", "der", "die", "das", "mit", "für", "wir", "sie", "ihre", "bei", "eine", "von", "zu", "auf", "ist", "als"}
ENGLISH = {"and", "the", "with", "for", "we", "you", "your", "our", "of", "to", "in", "is", "are", "will", "as"}


def language(text: str) -> str:
    ws = re.findall(r"[a-zäöüß]+", (text or "").lower())
    return "en" if sum(w in ENGLISH for w in ws) > sum(w in GERMAN for w in ws) else "de"

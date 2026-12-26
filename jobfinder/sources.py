"""Public job sources. Only the search words and the place are sent, nothing about the person."""
import base64
import html
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import requests

from . import match

UA = {"User-Agent": "JobFinder/1.0 (personal job search)"}
AGENCY = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service"
AGENCY_KEY = {**UA, "X-API-Key": "jobboerse-jobsuche"}  # the public key of their own web page
MAX_TEXTS = 80  # job texts read per search
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def clean(text: str) -> str:
    text = html.unescape(text or "")  # some boards send escaped HTML
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?i)<(br|/p|/li|/h\d|/div)[^>]*>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s*\n\s*", "\n", re.sub(r"[ \t\xa0]+", " ", text)).strip()[:15000]


def web(url: str) -> str:
    """Only real web addresses become links."""
    return url if urlparse(url or "").scheme in ("http", "https") else ""


def contact(text: str) -> str:
    """The application address in the ad, when exactly one looks like it."""
    found = list(dict.fromkeys(m.rstrip(".").lower() for m in EMAIL.findall(text or "")))
    found = [m for m in found if not re.search(r"datenschutz|privacy|no-?reply|arbeitsagentur", m)]
    likely = [m for m in found if re.search(r"bewerb|karriere|career|job|recruit|personal|\bhr\b|application", m)]
    return likely[0] if len(likely) == 1 else found[0] if len(found) == 1 else ""


def make(company, title, location, url, description, posted, source, hint="") -> dict:
    text = clean(description)
    return {"company": " ".join((company or "").split()), "title": " ".join((title or "").split()), "location": location or "", "url": web(url),
            "description": text, "posted": (posted or "")[:10], "source": source, "contact": contact(text), "lang": match.language(text or title), "kind": match.kind(f"{title} {hint or ''}")}


def _get(url, **kw):
    r = requests.get(url, timeout=25, **{"headers": UA, **kw})
    r.raise_for_status()
    return r


# how the agency sorts its offers; dual study places are published up to a year ahead, so their age does not matter
OFFERS = {"job": ("", {"angebotsart": 1, "veroeffentlichtseit": 28}), "internship": ("Praktikum ", {"angebotsart": 34, "veroeffentlichtseit": 28}),
          "dual": ("Duales Studium ", {"angebotsart": 4})}


def agency(p: dict) -> list[dict]:
    """Jobbörse of the German employment agency: all professions, internships and dual study places."""
    return [j for kind in p["kinds"] for j in _agency(p, kind, MAX_TEXTS // len(p["kinds"]))]


def _agency(p: dict, kind: str, most: int) -> list[dict]:
    hits, (prefix, offer) = {}, OFFERS[kind]
    for title in p["titles"]:
        for page in (1, 2):
            params = {"was": title if match.kind(title) == kind else prefix + title, "size": 100, "page": page, **offer}
            if p["city"] and not p["everywhere"]:
                params |= {"wo": p["city"], "umkreis": p["radius"]}
            rows = _get(AGENCY + "/pc/v6/jobs", params=params, headers=AGENCY_KEY).json().get("ergebnisliste") or []
            for h in rows:
                name, subject = h.get("stellenangebotsTitel") or "", h.get("studiengang") or ""
                if kind == "dual" and not match.score({"title": name}, p)["score"] and match.score({"title": subject}, p)["score"]:
                    h["stellenangebotsTitel"] = f"{name}: {subject}"  # often the title is only "Duales Studium"
                if h.get("referenznummer") and (kind != "dual" or h.get("ausbildungsart") == "DUALES_STUDIUM" or match.kind(name) == "dual"):
                    hits.setdefault(h["referenznummer"], {**h, "field": title if kind == "dual" else ""})
            if len(rows) < 100:
                break
            time.sleep(.3)
    rough = sorted(hits.values(), key=lambda h: -match.score({"title": h.get("stellenangebotsTitel"), "field": h["field"]}, p)["score"])
    out = []
    for h in rough[:most]:
        ref, detail = h["referenznummer"], {}
        try:
            detail = _get(f"{AGENCY}/pc/v4/jobdetails/{base64.b64encode(ref.encode()).decode()}", headers=AGENCY_KEY).json()
        except (requests.RequestException, ValueError):
            pass  # the job is still listed, only without its text
        place = ((h.get("stellenlokationen") or [{}])[0].get("adresse") or {}).get("ort", "")
        job = make(h.get("firma"), h.get("stellenangebotsTitel"), place, f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref}",
                        detail.get("stellenangebotsBeschreibung"), h.get("datumErsteVeroeffentlichung"), "Arbeitsagentur")
        out.append({**job, "kind": "dual", "field": h["field"]} if kind == "dual" else job)
        time.sleep(.15)
    return out


def place_ok(location: str, p: dict, remote: bool = False) -> bool:
    if p["everywhere"] or not p["city"] or not location:
        return True
    return p["city"].casefold() in location.casefold() or (p["remote"] and (remote or "remote" in location.casefold()))


def arbeitnow(p: dict) -> list[dict]:
    out = []
    for page in range(1, 6):
        rows = _get("https://www.arbeitnow.com/api/job-board-api", params={"page": page}).json().get("data", [])
        for j in rows:
            if place_ok(j.get("location", ""), p, j.get("remote") is True):
                day = time.strftime("%Y-%m-%d", time.localtime(j.get("created_at") or 0))
                out.append(make(j.get("company_name"), j.get("title"), j.get("location"), j.get("url"), j.get("description"), day, "Arbeitnow"))
        if not rows:
            break
        time.sleep(1)
    return out


BOARDS = [("personio", r"^([\w-]+)\.jobs\.personio\.(?:de|com)$", ""), ("recruitee", r"^([\w-]+)\.recruitee\.com$", ""),
          ("greenhouse", r"^(?:job-)?boards(?:\.eu)?\.greenhouse\.io$", r"^/([\w-]+)"), ("lever", r"^jobs(?:\.eu)?\.lever\.co$", r"^/([\w-]+)"),
          ("ashby", r"^jobs\.ashbyhq\.com$", r"^/([\w.-]+)")]


def board(url: str) -> tuple[str, str]:
    """The public job board behind a company's careers link."""
    u = urlparse(url if "//" in url else "https://" + url)
    for kind, host, path in BOARDS:
        h = re.match(host, (u.hostname or "").lower())
        m = re.match(path, u.path) if h and path else h
        if m:
            return kind, m.group(1)
    raise ValueError(f"{url}: only links from Personio, Greenhouse, Lever, Ashby and Recruitee can be read")


def company(url: str) -> list[dict]:
    kind, slug = board(url)
    name = slug.replace("-", " ").title()
    if kind == "personio":
        root = ET.fromstring(_get(f"https://{slug}.jobs.personio.de/xml").content)
        g = lambda e, k: (e.findtext(k) or "").strip()
        return [make(g(e, "subcompany") or name, g(e, "name"), g(e, "office"), f"https://{slug}.jobs.personio.de/job/{g(e, 'id')}",
                     "\n".join(d.findtext("value") or "" for d in e.iter("jobDescription")), g(e, "createdAt"), "Personio", g(e, "employmentType")) for e in root.findall("position")]
    if kind == "greenhouse":
        rows = _get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"}).json()["jobs"]
        return [make(name, j["title"], (j.get("location") or {}).get("name"), j["absolute_url"], j.get("content"), j.get("updated_at"), "Greenhouse") for j in rows]
    if kind == "lever":
        api = "api.eu.lever.co" if ".eu." in url else "api.lever.co"
        rows = _get(f"https://{api}/v0/postings/{slug}", params={"mode": "json"}).json()
        return [make(name, j["text"], (j.get("categories") or {}).get("location"), j["hostedUrl"], j.get("description"),
                     time.strftime("%Y-%m-%d", time.localtime((j.get("createdAt") or 0) / 1000)), "Lever", (j.get("categories") or {}).get("commitment")) for j in rows]
    if kind == "ashby":
        rows = _get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}").json()["jobs"]
        return [make(name, j["title"], j.get("location"), j.get("jobUrl"), j.get("descriptionPlain"), j.get("publishedAt"), "Ashby", j.get("employmentType")) for j in rows]
    rows = _get(f"https://{slug}.recruitee.com/api/offers/").json()["offers"]
    return [make(name, j["title"], j.get("location"), j.get("careers_url"), (j.get("description") or "") + (j.get("requirements") or ""),
                 j.get("published_at"), "Recruitee") for j in rows]


def search(p: dict, say=print) -> tuple[list[dict], list[str]]:
    """(jobs that fit, problems). One source that fails never stops the others."""
    if not p["titles"]:
        raise ValueError("Add at least one job title to your profile first")
    out, problems = [], []
    tasks = [("Arbeitsagentur", lambda: agency(p)), ("Arbeitnow", lambda: arbeitnow(p))]
    tasks += [(url, lambda url=url: [j for j in company(url) if place_ok(j["location"], p)]) for url in p["companies"]]
    for name, run in tasks:
        say(f"Searching {name}")
        try:
            found = run()
        except ValueError as e:
            problems.append(str(e) if name in str(e) else f"{name} sent an answer that could not be read")
            continue
        except (requests.RequestException, ET.ParseError, KeyError, TypeError):
            problems.append(f"{name} could not be reached")
            continue
        out += [{**j, "fit": f} for j in found if j["kind"] in p["kinds"] and (f := match.score(j, p))["score"] >= 30]
    return out, problems

"""Everything personal is kept in one folder outside the program: profile, jobs, documents, mail settings.
Passwords and mail tokens are not in it; they are in the password store of the computer (keyring)."""
import datetime as dt
import json
import os
import re
import shutil
import sys
import threading
import uuid
from pathlib import Path

LOCK = threading.RLock()
STATUSES = ("new", "saved", "hidden", "sending", "check", "applied", "interview", "offer", "rejected")
PROFILE = {"first_name": "", "last_name": "", "email": "", "phone": "", "address": "", "links": [], "titles": [], "skills": [], "avoid": [], "kinds": ["job"],
           "city": "", "radius": 30, "everywhere": False, "remote": True, "companies": [], "start": "", "letter_de": "", "letter_en": "",
           "tour": 0}


def home() -> Path:
    if os.environ.get("JOBFINDER_HOME"):
        base = Path(os.environ["JOBFINDER_HOME"])
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "JobFinder"
    else:
        base = Path.home() / ".jobfinder"
    base.mkdir(parents=True, exist_ok=True)
    return base


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def read(name: str, default):
    path = home() / name
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, type(default)):
            raise ValueError
        return data
    except (ValueError, OSError) as e:  # never look empty: the next save would wipe everything
        raise ValueError(f"{path} could not be read; nothing was changed") from e


def write(name: str, data) -> None:
    path = home() / name
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def profile() -> dict:
    return {**PROFILE, **read("profile.json", {})}


def _clean(value, kind):
    if isinstance(kind, bool):
        return value is True
    if isinstance(kind, int):
        return max(0, min(200, int(value)))
    if isinstance(kind, list):
        if not isinstance(value, list) or len(value) > 100:
            raise ValueError("Invalid list")
        return list(dict.fromkeys(str(v).strip()[:300] for v in value if str(v).strip()))
    if not isinstance(value, str) or len(value) > 8000:
        raise ValueError("Invalid text")
    return value.strip()


def save_profile(fields: dict) -> dict:
    with LOCK:
        p = {**profile(), **{k: _clean(v, PROFILE[k]) for k, v in fields.items() if k in PROFILE}}
        if p["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", p["email"]):
            raise ValueError("Enter a valid email address")
        write("profile.json", p)
        return p


def jobs() -> dict:
    return read("jobs.json", {})


def job(jid: str) -> dict:
    found = jobs().get(jid)
    if not found:
        raise ValueError("This job no longer exists")
    return found


def update(jid: str, **fields) -> dict:
    with LOCK:
        all_jobs = jobs()
        if jid not in all_jobs:
            raise ValueError("This job no longer exists")
        all_jobs[jid].update(fields)
        write("jobs.json", all_jobs)
        return all_jobs[jid]


def _key(j: dict) -> str:
    return re.sub(r"\W+", "", f"{j.get('company')}|{j.get('title')}|{j.get('location')}".casefold())


def add(found: list[dict]) -> int:
    """New jobs only: the same posting, also from a second source, is not added twice."""
    with LOCK:
        all_jobs = jobs()
        known = {_key(j) for j in all_jobs.values()} | {j["url"] for j in all_jobs.values() if j.get("url")}
        count = 0
        for j in found:
            if _key(j) in known or (j.get("url") and j["url"] in known):
                continue
            known |= {_key(j), j.get("url") or _key(j)}
            jid = uuid.uuid4().hex[:12]
            all_jobs[jid] = {"status": "new", "note": "", "letter": "", "messages": [], **j, "id": jid, "found": now()}
            count += 1
        write("jobs.json", all_jobs)
        return count


def documents() -> list[dict]:
    folder = home() / "documents"
    return [{"name": f.name, "kb": round(f.stat().st_size / 1024)} for f in sorted(folder.glob("*.pdf"))] if folder.exists() else []


def document(name: str) -> Path:
    if name not in {d["name"] for d in documents()}:
        raise ValueError(f"The document {name} does not exist")
    return home() / "documents" / name


def save_document(name: str, data: bytes) -> None:
    name = re.sub(r"[^\w .()-]+", "_", Path(name.replace("\\", "/")).name).strip(" .")
    if not name.lower().endswith(".pdf") or not data.startswith(b"%PDF"):
        raise ValueError("Only PDF files can be added")
    if len(data) > 10_000_000:
        raise ValueError("This file is too large (at most 10 MB)")
    folder = home() / "documents"
    folder.mkdir(exist_ok=True)
    (folder / name).write_bytes(data)


def erase() -> None:
    """Delete only what JobFinder wrote, never the folder itself (it may be one you chose)."""
    with LOCK:
        for name in ("profile.json", "jobs.json", "settings.json"):
            (home() / name).unlink(missing_ok=True)
        if (home() / "documents").exists():
            shutil.rmtree(home() / "documents")

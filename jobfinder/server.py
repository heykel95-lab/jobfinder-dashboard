"""The local web page. It listens on this computer only."""
import base64
import json
import re
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from . import letters, mail, match, sources, store, tablet

PORT = 8770
WEB = Path(__file__).parent / "web"
FILES = {"/": ("index.html", "text/html"), "/icon.png": ("icon.png", "image/png"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
SEARCH = {"running": False, "text": "", "problems": []}
SEND_LOCK = threading.Lock()


def state() -> dict:
    p = store.profile()
    return {"profile": p, "templates": {k: p[f"letter_{k}"] or letters.TEMPLATE[k] for k in ("de", "en")}, "jobs": list(store.jobs().values()),
            "documents": store.documents(), "mail": mail.status(), "search": SEARCH, "tablet": tablet.snapshot(), "folder": str(store.home())}


def run_search() -> None:
    try:
        found, problems = sources.search(store.profile(), lambda t: SEARCH.update(text=t))
        n = store.add(found)
        SEARCH.update(text=f"{n} new {'job' if n == 1 else 'jobs'} found", problems=problems)
    except Exception as e:
        SEARCH.update(text="The search stopped", problems=[str(e) if isinstance(e, ValueError) else "Unexpected problem, please try again"])
        if not isinstance(e, ValueError):
            raise
    finally:
        SEARCH["running"] = False


def start_search(_) -> dict:
    if not store.profile()["titles"]:
        raise ValueError("Add at least one job title to your profile first")
    with store.LOCK:
        if not SEARCH["running"]:
            SEARCH.update(running=True, text="Starting", problems=[])
            threading.Thread(target=run_search, daemon=True).start()
    return {}


def save_profile(b: dict) -> dict:
    for url in b.get("companies") or []:
        sources.board(str(url))
    if "kinds" in b and (not isinstance(b["kinds"], list) or not b["kinds"] or set(map(str, b["kinds"])) - set(match.KINDS)):
        raise ValueError("Choose at least one: jobs, internships or dual study places")
    p = store.save_profile(b)
    with store.LOCK:  # the match follows your profile
        jobs = store.jobs()
        for j in jobs.values():
            j["fit"] = match.score(j, p)
        store.write("jobs.json", jobs)
    return {}


def change_job(b: dict) -> dict:
    job, fields = store.job(b.get("id")), {}
    if "status" in b:
        if b["status"] not in store.STATUSES or b["status"] == "sending" or job["status"] == "sending":
            raise ValueError("This status cannot be set now")
        fields["status"] = b["status"]
        if b["status"] == "applied" and not job.get("applied"):
            fields["applied"] = store.now()
    for k, limit in (("note", 5000), ("letter", 12000), ("contact", 200)):
        if k in b:
            if not isinstance(b[k], str) or len(b[k]) > limit:
                raise ValueError("This text is too long")
            fields[k] = b[k]
    if b.get("lang") in ("de", "en"):
        fields["lang"] = b["lang"]
    return store.update(job["id"], **fields)


def add_job(b: dict) -> dict:
    if not str(b.get("title") or "").strip() or not str(b.get("company") or "").strip():
        raise ValueError("Enter the job title and the company")
    if b.get("url") and not sources.web(b["url"]):
        raise ValueError("The link must start with https://")
    j = sources.make(b["company"], b["title"], str(b.get("location") or ""), b.get("url"), str(b.get("description") or ""), "", "Added by you")
    if not store.add([{**j, "fit": match.score(j, store.profile()), "status": "saved"}]):
        raise ValueError("This job is already in your list")
    return {}


def send(b: dict) -> dict:
    """One click sends one application. A job that may already have been sent is never sent again by itself."""
    p = store.profile()
    if not (p["first_name"] and p["last_name"]):
        raise ValueError("Add your name to your profile first")
    letter = str(b.get("letter") or "").strip()
    if not letter:
        raise ValueError("Write the letter first")
    if re.search(r"\{\w+\}|\[[^\]\n]{1,40}\]", letter):
        raise ValueError("The letter still has a placeholder in brackets")
    with SEND_LOCK:
        job = store.job(b.get("id"))
        if job["status"] not in ("new", "saved"):
            raise ValueError("This application was already sent or needs a check")
        names, lang = [str(n) for n in b.get("documents") or []], job["lang"]
        files = [(("Anschreiben" if lang == "de" else "Cover_Letter") + ".pdf", letters.pdf(job, p, lang, letter))]
        files += [(n, store.document(n).read_bytes()) for n in names]
        if not names:
            raise ValueError("Choose at least your CV")
        to, before = str(b.get("to") or "").strip(), job["status"]
        store.update(job["id"], status="sending", letter=letter, contact=to)
        try:
            mail.send(to, str(b.get("subject") or letters.subject(job, p, lang)), letter, files)
        except mail.NotSent as e:
            store.update(job["id"], status=before)
            raise ValueError(f"Not sent: {e}") from None
        except Exception:
            store.update(job["id"], status="check", sent_to=to, applied=store.now())
            raise ValueError("The connection broke while sending. Look in your Sent folder, then set the status yourself.") from None
        store.update(job["id"], status="applied", sent_to=to, applied=store.now(), sent_files=[n for n, _ in files])
    return {}


def upload(b: dict) -> dict:
    try:
        data = base64.b64decode(b.get("data") or "", validate=True)
    except ValueError:
        raise ValueError("The file could not be read") from None
    store.save_document(str(b.get("name") or ""), data)
    return {}


def draft(b: dict) -> dict:
    lang = b.get("lang") if b.get("lang") in ("de", "en") else "de"
    job = store.update(store.job(b.get("id"))["id"], lang=lang)
    p = store.profile()
    return {"letter": letters.draft(job, p, lang), "subject": letters.subject(job, p, lang)}


def erase(b: dict) -> dict:
    if b.get("sure") != "DELETE":
        raise ValueError("Type DELETE to confirm")
    if SEARCH["running"]:
        raise ValueError("Wait until the search is finished")
    mail.disconnect()
    tablet.off()
    store.erase()
    return {}


def set_client(b: dict) -> dict:
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", str(b.get("client_id") or "").strip()):
        raise ValueError("An application (client) ID looks like 00000000-0000-0000-0000-000000000000")
    mail._save(microsoft_client_id=b["client_id"].strip())
    return {}


POSTS = {"/api/profile": save_profile, "/api/search": start_search, "/api/job": change_job, "/api/job/add": add_job, "/api/draft": draft, "/api/send": send,
         "/api/document": upload, "/api/document/delete": lambda b: store.document(str(b.get("name"))).unlink() or {}, "/api/erase": erase,
         "/api/mail/google": lambda b: mail.connect_google(b.get("address"), b.get("password")) or {}, "/api/mail/client": set_client,
         "/api/mail/outlook": lambda b: {"url": mail.outlook_start(f"http://localhost:{PORT}/oauth")},
         "/api/tablet/connect": lambda b: tablet.start(PORT) or {}, "/api/tablet/off": lambda b: tablet.off() or {},
         "/api/mail/disconnect": lambda b: mail.disconnect() or {}, "/api/mail/check": lambda b: {"new": mail.check()}}


ONLY_HERE = ("/api/tablet/connect", "/api/tablet/off", "/api/mail/outlook")  # these end on this computer


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code: int, body=b"", kind="application/json", **head):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind + ("" if "pdf" in kind or "png" in kind else "; charset=utf-8"), "Content-Length": str(len(data)), "Cache-Control": "no-store",
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "SAMEORIGIN",
                     "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'", **head}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def remote(self) -> bool:
        """Passed on by Tailscale, whatever address the request names."""
        return any(k.lower().startswith(("x-forwarded-", "tailscale-")) for k in self.headers)

    def allowed(self) -> bool:
        """Other web pages must not reach this one (also not through a changed DNS name). From other devices only you."""
        origin = self.headers.get("Origin")
        if self.remote():
            name = self.headers.get("Host")
            return tablet.allowed(name, self.headers.get("Tailscale-User-Login")) and (origin == f"https://{name}" or not origin and self.command == "GET")
        hosts = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
        return self.headers.get("Host") in hosts and (not origin or origin in {"http://" + h for h in hosts})

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "Not allowed"})
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in FILES:
                name, kind = FILES[u.path]
                return self.reply(200, (WEB / name).read_bytes(), kind)
            if u.path == "/api/state":
                return self.reply(200, state())
            if u.path == "/tablet.svg":
                return self.reply(200, tablet.qr(), "image/svg+xml")
            if u.path == "/letter.pdf":
                j = store.job(q.get("id"))
                return self.reply(200, letters.pdf(j, store.profile(), j["lang"], j["letter"]), "application/pdf")
            if u.path == "/document":
                return self.reply(200, store.document(q.get("name", "")).read_bytes(), "application/pdf")
            if u.path == "/oauth":
                try:
                    mail.outlook_finish(q.get("code", ""), q.get("state", ""))
                    problem = ""
                except (ValueError, mail.NotSent) as e:
                    problem = str(e)
                return self.reply(302, b"", Location="/#mail" + (":" + quote(problem) if problem else ""))
            self.reply(404, {"error": "Not found"})
        except (ValueError, OSError) as e:
            self.reply(400, {"error": str(e)})

    def do_POST(self):
        action = POSTS.get(self.path)
        if not self.allowed() or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.reply(403, {"error": "Not allowed"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if not action or size > 15_000_000:
                return self.reply(404 if not action else 413, {"error": "Not found" if not action else "This file is too large (at most 10 MB)"})
            body = json.loads(self.rfile.read(size) or b"{}")
            if self.path in ONLY_HERE and self.remote():
                raise ValueError("Please do this on the computer where JobFinder runs")
            if not isinstance(body, dict):
                raise ValueError("Invalid request")
            self.reply(200, action(body))
        except (ValueError, mail.NotSent) as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:
            print(f"Problem in {self.path}: {type(e).__name__}", flush=True)
            self.reply(500, {"error": "Something went wrong. Please try again."})


class Server(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True


def main(open_browser: bool = True) -> None:
    url = f"http://localhost:{PORT}"
    try:
        srv = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        print(f"JobFinder is already running: {url}")
        if open_browser:
            webbrowser.open(url)
        return
    for j in store.jobs().values():  # closed while sending: nobody knows whether it went out
        if j["status"] == "sending":
            store.update(j["id"], status="check", applied=j.get("applied") or store.now())
    print(f"JobFinder is running: {url}\nClose this window to stop it.", flush=True)
    if open_browser:
        threading.Timer(.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

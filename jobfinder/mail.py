"""Your own mailbox: Google (app password, IMAP and SMTP) or Outlook (Microsoft sign-in, Microsoft Graph).
Secrets are kept in the password store of the computer. Only emails that belong to one of your applications are kept."""
import base64
import datetime as dt
import email
import email.policy
import email.utils
import hashlib
import imaplib
import json
import re
import secrets
import smtplib
import time
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode

import keyring
import requests

from . import sources, store

SERVICE = "JobFinder"
LOGIN = "https://login.microsoftonline.com/common/oauth2/v2.0"
GRAPH = "https://graph.microsoft.com/v1.0/me"
SCOPES = "offline_access User.Read Mail.ReadWrite Mail.Send"
MAX_TOTAL = 18_000_000  # Gmail stops at 25 MB after encoding
PART = 1000  # Windows keeps at most about 1,280 characters per entry, Microsoft tokens can be longer
_signin: dict = {}


class NotSent(Exception):
    """Certainly not sent: trying again is safe."""


def keep(name: str, value: str) -> None:
    forget(name)
    parts = [value[i:i + PART] for i in range(0, len(value), PART)]
    for i, part in enumerate(parts):
        keyring.set_password(SERVICE, f"{name}.{i}", part)


def secret(name: str) -> str:
    out, i = "", 0
    while part := keyring.get_password(SERVICE, f"{name}.{i}"):
        out, i = out + part, i + 1
    return out


def forget(name: str) -> None:
    i = 0
    while keyring.get_password(SERVICE, f"{name}.{i}"):
        keyring.delete_password(SERVICE, f"{name}.{i}")
        i += 1


def settings() -> dict:
    return store.read("settings.json", {})


def _save(**fields) -> None:
    with store.LOCK:
        store.write("settings.json", {**settings(), **fields})


def client_id() -> str:
    shipped = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8")).get("microsoft_client_id", "")
    return settings().get("microsoft_client_id") or shipped


def status() -> dict:
    s = settings()
    return {"provider": s.get("provider", ""), "address": s.get("address", ""), "checked": s.get("checked", ""), "outlook_ready": bool(client_id())}


def disconnect() -> None:
    for name in ("google", "outlook"):
        forget(name)
    _save(provider="", address="", checked="")


# ---------------------------------------------------------------- Google
def connect_google(address: str, password: str) -> None:
    password = "".join((password or "").split())
    if "@" not in (address or "") or not password:
        raise ValueError("Enter your Gmail address and the app password")
    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=30) as box:
            box.login(address.strip(), password)
    except imaplib.IMAP4.error:
        raise ValueError("Google did not accept this. Use a 16-letter app password, not your normal password.") from None
    except OSError:
        raise ValueError("Google could not be reached. Check your internet connection.") from None
    disconnect()
    keep("google", password)
    _save(provider="google", address=address.strip())


def _google_send(to, subject, body, files) -> None:
    s, m = settings(), EmailMessage()
    m["From"], m["To"], m["Subject"] = s["address"], to, subject
    m["Date"], m["Message-ID"] = email.utils.formatdate(localtime=True), email.utils.make_msgid(domain=s["address"].rsplit("@", 1)[-1])
    m.set_content(body)
    for name, data in files:
        m.add_attachment(data, maintype="application", subtype="pdf", filename=name)
    try:
        smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60)
    except OSError:
        raise NotSent("Google could not be reached") from None
    try:
        try:
            smtp.login(s["address"], secret("google"))
        except (smtplib.SMTPException, OSError):
            raise NotSent("Google did not accept the app password. Connect your mailbox again.") from None
        try:
            smtp.send_message(m)
        except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused, smtplib.SMTPDataError):
            raise NotSent("Google refused this email. Check the address and the attachments.") from None
    finally:
        smtp.close()


def _google_read(since: dt.date, wanted):
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()  # IMAP wants English month names in every language
    with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=60) as box:
        box.login(settings()["address"], secret("google"))
        box.select("INBOX", readonly=True)
        ids = box.uid("search", None, "SINCE", f"{since.day:02d}-{months[since.month - 1]}-{since.year}")[1][0].split()
        for uid in ids[-500:]:
            raw = next((x[1] for x in box.uid("fetch", uid, "(BODY.PEEK[HEADER])")[1] if isinstance(x, tuple)), b"")
            head = email.message_from_bytes(raw, policy=email.policy.default)
            sender, subject = str(head["From"] or ""), str(head["Subject"] or "")
            if not wanted(sender, subject):
                continue  # private mail is never opened
            raw = next((x[1] for x in box.uid("fetch", uid, "(BODY.PEEK[])")[1] if isinstance(x, tuple)), b"")
            full = email.message_from_bytes(raw, policy=email.policy.default)
            part = full.get_body(("plain", "html"))
            try:
                when = email.utils.parsedate_to_datetime(str(head["Date"])).astimezone().strftime("%Y-%m-%d %H:%M")
            except (TypeError, ValueError):
                when = store.now()
            yield {"key": str(head["Message-ID"] or uid.decode()), "from": sender, "subject": subject, "at": when,
                   "text": sources.clean(part.get_content()) if part else ""}


# ---------------------------------------------------------------- Outlook
def outlook_start(redirect: str) -> str:
    """The Microsoft sign-in page. The password is typed there and never seen by JobFinder."""
    if not client_id():
        raise ValueError("Outlook is not set up in this copy yet. See the guide, 'Outlook: one-time setup'.")
    verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
    _signin.clear()
    _signin.update(state=state, verifier=verifier, redirect=redirect, at=time.time())
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return f"{LOGIN}/authorize?" + urlencode({"client_id": client_id(), "response_type": "code", "redirect_uri": redirect, "scope": SCOPES, "state": state,
                                              "code_challenge": challenge, "code_challenge_method": "S256", "prompt": "select_account"})


def _token(**fields) -> str:
    try:
        r = requests.post(f"{LOGIN}/token", data={"client_id": client_id(), "scope": SCOPES, **fields}, timeout=30)
        data = r.json()
    except (requests.RequestException, ValueError):
        raise NotSent("Microsoft could not be reached") from None
    if not data.get("access_token"):
        raise NotSent("The Microsoft sign-in has expired. Connect Outlook again.")
    if data.get("refresh_token"):
        keep("outlook", data["refresh_token"])
    return data["access_token"]


def outlook_finish(code: str, state: str) -> None:
    ok = _signin and secrets.compare_digest(_signin["state"], state or "") and time.time() - _signin["at"] < 900
    signin = dict(_signin)
    _signin.clear()
    if not ok or not code:
        raise ValueError("The sign-in was not completed. Try again.")
    disconnect()
    token = _token(grant_type="authorization_code", code=code, redirect_uri=signin["redirect"], code_verifier=signin["verifier"])
    me = requests.get(GRAPH, headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
    _save(provider="outlook", address=me.get("mail") or me.get("userPrincipalName") or "Outlook")


def _head() -> dict:
    return {"Authorization": f"Bearer {_token(grant_type='refresh_token', refresh_token=secret('outlook'))}"}


def _outlook_send(to, subject, body, files) -> None:
    """A draft first, then the files, then send: until the last step nothing has gone out."""
    head = _head()
    try:
        r = requests.post(f"{GRAPH}/messages", headers=head, timeout=60, json={"subject": subject, "body": {"contentType": "Text", "content": body},
                                                                             "toRecipients": [{"emailAddress": {"address": to}}]})
        r.raise_for_status()
        url = f"{GRAPH}/messages/{r.json()['id']}"
        for name, data in files:
            if len(data) < 3_000_000:
                requests.post(f"{url}/attachments", headers=head, timeout=120, json={"@odata.type": "#microsoft.graph.fileAttachment", "name": name,
                              "contentType": "application/pdf", "contentBytes": base64.b64encode(data).decode()}).raise_for_status()
                continue
            up = requests.post(f"{url}/attachments/createUploadSession", headers=head, timeout=60,
                               json={"AttachmentItem": {"attachmentType": "file", "name": name, "size": len(data)}})
            up.raise_for_status()
            step = 320 * 1024 * 10
            for i in range(0, len(data), step):
                chunk = data[i:i + step]
                requests.put(up.json()["uploadUrl"], data=chunk, timeout=120, headers={"Content-Type": "application/octet-stream",
                             "Content-Range": f"bytes {i}-{i + len(chunk) - 1}/{len(data)}"}).raise_for_status()
    except (requests.RequestException, KeyError, ValueError):
        raise NotSent("Outlook did not accept the email. A draft may be left in your mailbox.") from None
    r = requests.post(f"{url}/send", headers=head, timeout=60)
    if 400 <= r.status_code < 500:
        raise NotSent("Outlook refused to send this email. The draft is in your mailbox.")
    r.raise_for_status()


def _outlook_read(since: dt.date, wanted):
    head = {**_head(), "Prefer": 'outlook.body-content-type="text"'}
    url = f"{GRAPH}/mailFolders/inbox/messages?" + urlencode({"$filter": f"receivedDateTime ge {since}T00:00:00Z", "$orderby": "receivedDateTime desc",
                                                             "$select": "subject,from,receivedDateTime", "$top": 100})
    for _ in range(5):
        page = requests.get(url, headers=head, timeout=60)
        page.raise_for_status()
        for m in page.json()["value"]:
            a = (m.get("from") or {}).get("emailAddress") or {}
            sender, subject = f"{a.get('name', '')} <{a.get('address', '')}>", m.get("subject") or ""
            if not wanted(sender, subject):
                continue  # private mail is never opened
            full = requests.get(f"{GRAPH}/messages/{m['id']}", params={"$select": "body"}, headers=head, timeout=60)
            full.raise_for_status()
            when = dt.datetime.fromisoformat(m["receivedDateTime"].replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
            yield {"key": m["id"], "from": sender, "subject": subject, "at": when, "text": sources.clean(full.json()["body"]["content"])}
        url = page.json().get("@odata.nextLink")
        if not url:
            return


# ---------------------------------------------------------------- both
def send(to: str, subject: str, body: str, files: list[tuple[str, bytes]]) -> None:
    provider = settings().get("provider")
    if not provider:
        raise NotSent("Connect your mailbox first")
    if not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", to or ""):
        raise NotSent("Enter one valid email address of the employer")
    if sum(len(d) for _, d in files) > MAX_TOTAL:
        raise NotSent("The attachments are too large together (at most 18 MB)")
    (_google_send if provider == "google" else _outlook_send)(to, " ".join(subject.split()), body, files)


KINDS = [("rejection", r"leider|unfortunately|absage|not (be )?mov(e|ing) forward|other candidates|andere[nr]? (kandidat|bewerber)|nicht (weiter )?berücksichtigen"),
         ("interview", r"vorstellungsgespräch|kennenlern|einladung|interview|laden (sie|dich)|telefonat|invite you"),
         ("receipt", r"eingangsbestätigung|bewerbung (ist )?(bei uns )?eingegangen|(dank|danke) für (ihre|deine) bewerbung|thank you for (applying|your application)|received your application")]
COMMON = {"gmbh", "group", "gruppe", "holding", "germany", "deutschland", "company", "service", "services", "solutions", "international", "the", "und", "and"}
FREE = {"gmail.com", "googlemail.com", "gmx.de", "gmx.net", "web.de", "outlook.com", "outlook.de", "hotmail.com", "hotmail.de", "t-online.de", "yahoo.com", "yahoo.de", "icloud.com"}


def kind(text: str) -> str:
    return next((k for k, pattern in KINDS if re.search(pattern, text, re.I)), "reply")


def belongs(job: dict, sender: str, subject: str) -> bool:
    """From the address or company domain you applied to, or the company is named in full."""
    address = email.utils.parseaddr(sender)[1].lower()
    to = (job.get("sent_to") or job.get("contact") or "").lower()
    if to and address == to:
        return True
    domain = to.rsplit("@", 1)[-1]
    if to and domain not in FREE and address.rsplit("@", 1)[-1] == domain:
        return True
    ws = [w for w in re.findall(r"\w{3,}", job["company"].casefold()) if w not in COMMON]
    text = f"{sender} {subject}".casefold()
    return bool(ws) and len("".join(ws)) >= 5 and all(re.search(rf"\b{re.escape(w)}\b", text) for w in ws)


def check() -> int:
    """New emails about your applications. The status of a job is only changed by you."""
    provider = settings().get("provider")
    if not provider:
        raise ValueError("Connect your mailbox first")
    sent = [j for j in store.jobs().values() if j["status"] in ("applied", "check", "interview", "offer", "rejected")]
    pick = lambda sender, subject: [j for j in sent if belongs(j, sender, subject)]
    count = 0
    try:
        found = list((_google_read if provider == "google" else _outlook_read)(dt.date.today() - dt.timedelta(days=45), pick)) if sent else []
    except NotSent as e:
        raise ValueError(str(e)) from None
    except (OSError, imaplib.IMAP4.error, requests.RequestException, KeyError):
        raise ValueError("The mailbox could not be read. Connect it again if this keeps happening.") from None
    with store.LOCK:
        for m in found:
            jobs = pick(m["from"], m["subject"])
            named = [j for j in jobs if j["title"].casefold() in f"{m['subject']} {m['text']}".casefold()]
            for j in (named or jobs)[:1] if len(named or jobs) == 1 else jobs:
                old = store.job(j["id"])["messages"]
                if m["key"] in {x["key"] for x in old} or m["at"][:10] < (j.get("applied") or "")[:10]:
                    continue
                store.update(j["id"], messages=old + [{**m, "text": m["text"][:8000], "kind": kind(m["subject"] + " " + m["text"])}])
                count += 1
        _save(checked=store.now())
    return count

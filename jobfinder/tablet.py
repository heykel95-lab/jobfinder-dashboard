"""JobFinder on your own iPad, tablet or phone, through Tailscale (a free private network between your devices).
JobFinder still listens on this computer only. "tailscale serve" passes requests on from your own devices; nothing is on the internet."""
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from . import store

HTTPS = 8443  # not the standard port, so another program shared through Tailscale is never replaced
LINK = re.compile(r"https://login\.tailscale\.com/\S+")
WORK = {"running": False, "link": "", "problem": ""}
QUIET = {"stdin": subprocess.DEVNULL, "encoding": "utf-8", "errors": "replace", "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def exe() -> str | None:
    known = (Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tailscale/tailscale.exe", Path("/Applications/Tailscale.app/Contents/MacOS/Tailscale"))
    return next((str(k) for k in known if k.exists()), None) or shutil.which("tailscale")


def saved() -> dict:
    return store.read("settings.json", {}).get("tablet") or {}


def _save(d: dict) -> None:
    with store.LOCK:
        store.write("settings.json", {**store.read("settings.json", {}), "tablet": d})


def host() -> str:
    d = saved()
    return f"{d['host']}:{HTTPS}" if d.get("host") else ""


def allowed(name: str | None, login: str | None) -> bool:
    """Only your own Tailscale account on your own address. Tailscale sets the login itself and removes a faked one."""
    d = saved()
    return bool(d.get("host") and d.get("login") and name == host() and (login or "").lower() == d["login"].lower())


def snapshot() -> dict:
    return {"installed": bool(exe()), "url": f"https://{host()}/" if host() else "", **WORK}


def _run(*args) -> str:
    return subprocess.run([exe(), *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, **QUIET).stdout


def me(status: dict) -> dict:
    if status.get("BackendState") != "Running":
        raise ValueError("Tailscale is not signed in on this computer. Open Tailscale, sign in, then try again.")
    own = status.get("Self") or {}
    name = (own.get("DNSName") or "").rstrip(".").lower()
    login = ((status.get("User") or {}).get(str(own.get("UserID"))) or {}).get("LoginName") or ""
    if not name or not login:
        raise ValueError("Tailscale did not report the address of this computer. Try again in a minute.")
    return {"host": name, "login": login}


def connect(port: int) -> None:
    target = f"http://127.0.0.1:{port}"
    try:
        who = me(json.loads(_run("status", "--json")))
        web = json.loads(_run("serve", "status", "--json") or "{}").get("Web") or {}
    except (json.JSONDecodeError, OSError, subprocess.SubprocessError):
        raise ValueError("Tailscale is not running on this computer. Start it, then try again.") from None
    used = [h.get("Proxy") for name, site in web.items() if name.endswith(f":{HTTPS}") for h in (site.get("Handlers") or {}).values()]
    if any(u != target for u in used):
        raise ValueError(f"Another program already uses port {HTTPS} in Tailscale")
    # the first time, Tailscale prints a link where you allow this once, and waits for it
    p = subprocess.Popen([exe(), "serve", "--bg", f"--https={HTTPS}", target], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **QUIET)
    stop = threading.Timer(600, p.kill)
    stop.start()
    said = []
    try:
        for line in p.stdout:
            said.append(line.strip())
            if m := LINK.search(line):
                WORK["link"] = m.group(0)
        code = p.wait()
    finally:
        stop.cancel()
    if code:
        raise ValueError("Tailscale could not share JobFinder: " + (" ".join(x for x in said if x)[-300:] or "no reason given"))
    _save(who)


def start(port: int) -> None:
    if not exe():
        raise ValueError("Install Tailscale on this computer first")
    with store.LOCK:
        if WORK["running"]:
            return
        WORK.update(running=True, link="", problem="")

    def work():
        try:
            connect(port)
        except (ValueError, OSError) as e:
            WORK["problem"] = str(e)
        finally:
            WORK.update(running=False, link="")
    threading.Thread(target=work, daemon=True).start()


def off() -> None:
    """The address is refused at once, even if Tailscale does not answer."""
    if not saved():
        return
    _save({})
    try:
        if exe():
            _run("serve", f"--https={HTTPS}", "off")
    except (OSError, subprocess.SubprocessError):
        pass


def qr() -> bytes:
    """The address as a QR code (SVG), to scan with the camera of the iPad."""
    from reportlab.graphics import renderSVG
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    if not host():
        raise ValueError("No device is connected yet")
    d = Drawing(200, 200)
    d.add(QrCodeWidget(f"https://{host()}/", barWidth=200, barHeight=200, barLevel="M"))
    return renderSVG.drawToString(d).encode("utf-8")

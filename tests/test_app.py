"""No test touches the internet, a real mailbox or the real password store."""
import base64
import http.client
import json
import threading

import pytest

from jobfinder import letters, mail, match, server, sources, store, tablet


@pytest.fixture(autouse=True)
def safe(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBFINDER_HOME", str(tmp_path / "home"))
    vault = {}
    monkeypatch.setattr(mail.keyring, "set_password", lambda s, n, v: vault.__setitem__((s, n), v))
    monkeypatch.setattr(mail.keyring, "get_password", lambda s, n: vault.get((s, n)))
    monkeypatch.setattr(mail.keyring, "delete_password", lambda s, n: vault.pop((s, n)))

    def offline(*a, **k):
        raise AssertionError("a test tried to use the internet")
    for name in ("get", "post", "put"):
        monkeypatch.setattr(mail.requests, name, offline)
    monkeypatch.setattr(mail.imaplib, "IMAP4_SSL", offline)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", offline)
    monkeypatch.setattr(tablet, "exe", lambda: None)
    return vault


def job(**kw):
    store.add([{**sources.make("Example GmbH", "Project manager", "Hamburg", "https://example.com/1", "We work with Scrum and look for you. Apply: jobs@example.com", "2026-01-02", "Test"), **kw}])
    return list(store.jobs().values())[-1]


def ready():
    store.save_profile({"first_name": "Alex", "last_name": "Sample", "titles": ["Project manager"], "skills": ["Scrum"]})
    store.save_document("CV.pdf", b"%PDF-1.4 test")
    return job()


def test_score_follows_the_profile():
    p = {**store.PROFILE, "titles": ["Project manager", "Nurse"], "skills": ["Scrum", "R"], "avoid": ["Intern"]}
    good = match.score({"title": "Project Manager (m/f/d)", "description": "Scrum and more"}, p)
    assert good["score"] == 72 and "Your skills in the ad: Scrum" in good["reasons"]
    assert match.score({"title": "Intern project manager", "description": ""}, p)["score"] == 0
    assert match.score({"title": "Cook", "description": "great restaurant"}, p)["score"] == 0


def test_internships_and_dual_study_places(monkeypatch):
    for title, kind in (("Duales Studium Maschinenbau (m/w/d)", "dual"), ("Dualer Student Informatik", "dual"), ("Praktikum im Marketing", "internship"), ("Marketing Intern", "internship"),
                        ("International Sales Manager", "job"), ("Referent Interne Revision", "job"), ("Werkstudent Marketing", "job")):
        assert match.kind(title) == kind, title
    assert sources.make("A", "Marketing helper", "", "", "", "", "", "intern")["kind"] == "internship"
    asked = []

    def get(url, params=None, **kw):
        if not params:
            return Answer({"stellenangebotsBeschreibung": "Text"})
        asked.append((params["was"], params["angebotsart"]))
        rows = {1: [("1", "Marketing manager", "")], 34: [("2", "Praktikum Marketing", "")], 4: [("3", "Duales Studium (m/w/d)", "Marketing"), ("4", "Ausbildung Marketing", ""), ("5", "Duales Studium BWL", "BWL")]}[params["angebotsart"]]
        return Answer({"ergebnisliste": [{"referenznummer": r, "stellenangebotsTitel": t, "studiengang": s, "firma": "A"} for r, t, s in rows]})
    monkeypatch.setattr(sources, "_get", get)
    monkeypatch.setattr(sources, "arbeitnow", lambda p: [sources.make("B", "Marketing Internship", "", "", "", "", "")])
    monkeypatch.setattr(sources.time, "sleep", lambda s: None)
    found, _ = sources.search({**store.PROFILE, "titles": ["Marketing"], "kinds": ["internship", "dual"]}, lambda t: None)
    assert asked == [("Praktikum Marketing", 34), ("Duales Studium Marketing", 4)]
    assert [(j["title"], j["kind"]) for j in found] == [("Praktikum Marketing", "internship"), ("Duales Studium (m/w/d): Marketing", "dual"), ("Duales Studium BWL", "dual"), ("Marketing Internship", "internship")]
    found, _ = sources.search({**store.PROFILE, "titles": ["Marketing"]}, lambda t: None)
    assert [j["title"] for j in found] == ["Marketing manager"]
    with pytest.raises(ValueError, match="at least one"):
        server.save_profile({"kinds": []})
    p, place = {**store.PROFILE, "first_name": "Alex"}, {"title": "Duales Studium BWL", "company": "A", "kind": "dual"}
    assert letters.subject(place, p, "de") == "Bewerbung: Duales Studium BWL – Alex" and "Ausschreibung „Duales Studium BWL“ bei A" in letters.draft(place, p, "de")
    assert "Position Koch bei A" in letters.draft({"title": "Koch", "company": "A"}, p, "de")


def test_the_tour_continues_where_you_stopped():
    store.save_profile({"tour": 3})
    server.save_profile({"first_name": "Alex"})
    assert store.profile()["tour"] == 3
    store.erase()
    assert store.profile()["tour"] == 0


def test_same_job_from_two_sources_is_added_once_and_damaged_files_stay():
    j = sources.make("A", "Cook", "Kiel", "https://a.example/1", "", "", "x")
    assert store.add([j, {**j, "url": "https://b.example/2"}]) == 1
    (store.home() / "jobs.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        store.add([j])
    assert (store.home() / "jobs.json").read_text(encoding="utf-8") == "{broken"


def test_documents_stay_in_their_folder():
    store.save_document("..\\..\\evil/../CV.pdf", b"%PDF-1.4")
    assert [d["name"] for d in store.documents()] == ["CV.pdf"]
    for name, data in (("a.exe", b"%PDF"), ("a.pdf", b"MZ")):
        with pytest.raises(ValueError):
            store.save_document(name, data)
    with pytest.raises(ValueError):
        store.document("../profile.json")


def test_sources_clean_text_links_and_company_boards():
    j = sources.make("A", "B", "", "javascript:alert(1)", "&lt;p&gt;Hi &amp;amp; hello&lt;/p&gt;<script>x</script> bewerbung@a.de datenschutz@a.de", "", "")
    assert j["url"] == "" and j["contact"] == "bewerbung@a.de" and "script" not in j["description"] and "Hi & hello" in j["description"]
    assert sources.board("https://boards.greenhouse.io/acme/jobs/1") == ("greenhouse", "acme") and sources.board("acme.jobs.personio.de") == ("personio", "acme")
    for bad in ("http://localhost/x", "https://evil.example/?jobs.lever.co/x"):
        with pytest.raises(ValueError):
            sources.board(bad)


def test_one_broken_source_does_not_stop_the_search(monkeypatch):
    p = {**store.PROFILE, "titles": ["Cook"], "city": "Kiel"}
    monkeypatch.setattr(sources, "agency", lambda p: (_ for _ in ()).throw(sources.requests.ConnectionError()))
    monkeypatch.setattr(sources, "arbeitnow", lambda p: [sources.make("A", "Cook", "Kiel", "", "", "", "")])
    found, problems = sources.search(p, lambda t: None)
    assert len(found) == 1 and problems == ["Arbeitsagentur could not be reached"]


def test_letter_is_filled_in_and_becomes_a_pdf():
    j = ready()
    p = store.save_profile({"start": "1 March"})
    text = letters.draft(j, p, "en")
    assert "Project manager at Example GmbH" in text and "Scrum" in text and "1 March" in text and "{" not in text
    assert letters.pdf({**j, "company": "Müller & <Söhne>"}, p, "de", text + "\n\nŁódź").startswith(b"%PDF")


def send(j, **kw):
    return server.send({"id": j["id"], "to": "jobs@example.com", "letter": "Dear team", "documents": ["CV.pdf"], **kw})


def test_an_application_goes_out_once(monkeypatch):
    j, out = ready(), []
    monkeypatch.setattr(mail, "send", lambda *a: out.append(a))
    for bad in ({"letter": "Dear [Name]"}, {"letter": "Dear {name}"}, {"documents": []}, {"documents": ["other.pdf"]}):
        with pytest.raises(ValueError):
            send(j, **bad)
    send(j)
    with pytest.raises(ValueError, match="already sent"):
        send(j)
    assert len(out) == 1 and [n for n, _ in out[0][3]] == ["Cover_Letter.pdf", "CV.pdf"]
    assert store.job(j["id"])["status"] == "applied" and store.job(j["id"])["sent_to"] == "jobs@example.com"


def test_failed_and_uncertain_sending(monkeypatch):
    j = ready()
    with pytest.raises(ValueError, match="Not sent"):
        send(j)  # no mailbox
    assert store.job(j["id"])["status"] == "new"

    def broken(*a):
        raise OSError
    monkeypatch.setattr(mail, "send", broken)
    with pytest.raises(ValueError, match="Sent folder"):
        send(j)
    assert store.job(j["id"])["status"] == "check"


def test_google_sends_with_attachments(monkeypatch):
    sent = []

    class Smtp:
        def __init__(self, host, port, timeout): assert (host, port) == ("smtp.gmail.com", 465)
        def login(self, user, password): assert (user, password) == ("a@gmail.com", "abcd")
        def send_message(self, m): sent.append(m)
        def close(self): pass
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Smtp)
    mail.keep("google", "abcd")
    mail._save(provider="google", address="a@gmail.com")
    mail.send("jobs@example.com", "Hello\nBcc: x@y.z", "Text", [("CV.pdf", b"%PDF")])
    assert sent[0]["Bcc"] is None and [a.get_filename() for a in sent[0].iter_attachments()] == ["CV.pdf"]
    with pytest.raises(mail.NotSent):
        mail.send("a@b.de, c@d.de", "x", "x", [])


class Answer:
    def __init__(self, data=None, code=200): self.data, self.status_code = data or {}, code
    def json(self): return self.data
    def raise_for_status(self):
        if self.status_code >= 400:
            raise mail.requests.HTTPError()


def test_outlook_sign_in_and_sending(monkeypatch, safe):
    calls, token = [], "r" * 2500

    def post(url, **kw):
        calls.append(url)
        if url.endswith("/token"):
            return Answer({"access_token": "a", "refresh_token": token})
        return Answer({"id": "m1", "uploadUrl": "https://upload.example"})
    monkeypatch.setattr(mail.requests, "post", post)
    monkeypatch.setattr(mail.requests, "get", lambda url, **kw: Answer({"mail": "a@outlook.com"}))
    monkeypatch.setattr(mail.requests, "put", lambda url, **kw: calls.append(kw["headers"]["Content-Range"]) or Answer())
    mail._save(microsoft_client_id="0" * 8 + "-0000-0000-0000-" + "0" * 12)
    url = mail.outlook_start("http://localhost:8770/oauth")
    state = url.split("state=")[1].split("&")[0]
    with pytest.raises(ValueError):
        mail.outlook_finish("code", "wrong")
    state = mail.outlook_start("http://localhost:8770/oauth").split("state=")[1].split("&")[0]
    mail.outlook_finish("code", state)
    assert mail.status()["address"] == "a@outlook.com" and mail.secret("outlook") == token
    assert all(len(v) <= 1000 for v in safe.values())  # fits the Windows password store
    mail.send("jobs@example.com", "Hi", "Text", [("small.pdf", b"x"), ("big.pdf", b"x" * 4_000_000)])
    assert calls[-1].endswith("/m1/send") and "bytes 3276800-3999999/4000000" in calls
    mail.disconnect()
    assert not safe


def test_answers_are_found_and_private_mail_stays_closed(monkeypatch):
    j = ready()
    store.update(j["id"], status="applied", sent_to="jobs@example.com", applied="2026-01-03 10:00")
    opened = []

    def reader(since, wanted):
        for sender, subject, text in (("Friend <x@gmail.com>", "Dinner", "private"), ("HR <hr@example.com>", "Your application", "Unfortunately no"), ("HR <hr@example.com>", "Your application", "Unfortunately no")):
            if wanted(sender, subject):
                opened.append(subject)
                yield {"key": "k1", "from": sender, "subject": subject, "at": "2026-01-05 09:00", "text": text}
    monkeypatch.setattr(mail, "_google_read", reader)
    mail._save(provider="google", address="a@gmail.com")
    assert mail.check() == 1 and mail.check() == 0 and "Dinner" not in opened
    now = store.job(j["id"])
    assert now["messages"][0]["kind"] == "rejection" and now["status"] == "applied"  # you decide about the status


def test_the_page_only_answers_this_computer(monkeypatch):
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    monkeypatch.setattr(server, "PORT", srv.server_port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def ask(method, path, body=None, **head):
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
        c.request(method, path, json.dumps(body) if body is not None else None, {"Host": f"localhost:{srv.server_port}", "Content-Type": "application/json", **head})
        r = c.getresponse()
        return r.status, r.read()
    try:
        assert ask("GET", "/api/state")[0] == 200 and b"JobFinder" in ask("GET", "/")[1]
        assert ask("GET", "/api/state", Host="evil.example")[0] == 403
        assert ask("POST", "/api/profile", {"city": "Kiel"}, Origin="https://evil.example")[0] == 403
        assert ask("POST", "/api/profile", {"city": "Kiel"}, **{"Content-Type": "text/plain"})[0] == 403
        assert ask("POST", "/api/profile", {"city": "Kiel"})[0] == 200 and store.profile()["city"] == "Kiel"
        assert ask("POST", "/api/document", {"name": "CV.pdf", "data": base64.b64encode(b"%PDF-1").decode()})[0] == 200
        assert ask("GET", "/document?name=CV.pdf") == (200, b"%PDF-1") and ask("GET", "/document?name=../profile.json")[0] == 400
        # your own iPad through Tailscale, and nobody else
        ipad = {"Host": "pc.tail1.ts.net:8443", "Tailscale-User-Login": "me@example.com", "X-Forwarded-For": "100.64.0.2"}
        assert ask("GET", "/api/state", **ipad)[0] == 403  # not connected yet
        tablet._save({"host": "pc.tail1.ts.net", "login": "me@example.com"})
        web = {**ipad, "Origin": "https://pc.tail1.ts.net:8443"}
        assert ask("GET", "/api/state", **ipad)[0] == 200 and ask("POST", "/api/profile", {"city": "Ulm"}, **web)[0] == 200
        for bad in ({"Tailscale-User-Login": "other@example.com"}, {"Host": f"localhost:{srv.server_port}"}, {"Host": "evil.example"}):
            assert ask("GET", "/api/state", **{**ipad, **bad})[0] == 403
        assert ask("POST", "/api/profile", {"city": "X"}, **ipad)[0] == 403 and ask("POST", "/api/profile", {"city": "X"}, **{**web, "Origin": "https://evil.example"})[0] == 403
        assert ask("POST", "/api/tablet/off", {}, **web)[0] == 400 and b"<svg" in ask("GET", "/tablet.svg")[1]
        assert ask("POST", "/api/tablet/off", {})[0] == 200 and ask("GET", "/api/state", **ipad)[0] == 403
        assert ask("POST", "/api/erase", {"sure": "no"})[0] == 400 and ask("POST", "/api/erase", {"sure": "DELETE"})[0] == 200
        assert store.profile() == store.PROFILE and store.documents() == []
    finally:
        srv.shutdown()
        srv.server_close()


def test_tailscale_connects_without_replacing_another_program(monkeypatch):
    status = {"BackendState": "Running", "Self": {"DNSName": "PC.tail1.ts.net.", "UserID": 7}, "User": {"7": {"LoginName": "me@example.com"}}}
    assert tablet.me(status) == {"host": "pc.tail1.ts.net", "login": "me@example.com"}
    with pytest.raises(ValueError, match="not signed in"):
        tablet.me({**status, "BackendState": "NeedsLogin"})
    shared = {"Web": {"pc.tail1.ts.net:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:1"}}}}}
    started = []

    class Process:
        def __init__(self, args, **kw): started.append(args); self.stdout = ["Available within your tailnet"]
        def wait(self): return 0
        def kill(self): pass
    monkeypatch.setattr(tablet, "exe", lambda: "tailscale")
    monkeypatch.setattr(tablet, "_run", lambda *a: json.dumps(status if a[0] == "status" else shared))
    monkeypatch.setattr(tablet.subprocess, "Popen", Process)
    tablet.connect(8770)
    assert started == [["tailscale", "serve", "--bg", "--https=8443", "http://127.0.0.1:8770"]] and tablet.host() == "pc.tail1.ts.net:8443"
    shared["Web"]["pc.tail1.ts.net:8443"] = {"Handlers": {"/": {"Proxy": "http://127.0.0.1:9"}}}
    with pytest.raises(ValueError, match="Another program"):
        tablet.connect(8770)
    assert len(started) == 1

"""python -m jobfinder --demo: invented person, companies and emails in a temporary folder. Nothing is sent or searched for real."""
import datetime as dt
import os
import tempfile

from . import letters, mail, match, sources, store, tablet


def day(n: int) -> str:
    return (dt.date.today() - dt.timedelta(days=n)).isoformat()


def start() -> None:
    os.environ["JOBFINDER_HOME"] = tempfile.mkdtemp(prefix="jobfinder-demo-")
    mail.SERVICE = "JobFinder-demo"  # never touches a real saved password
    p = store.save_profile({"first_name": "Alex", "last_name": "Sample", "email": "alex.sample@example.com", "phone": "+49 000 000000", "address": "Example Street 1, Hamburg",
                            "kinds": ["job", "internship", "dual"], "titles": ["Project manager", "Projektmanager", "Product manager"], "avoid": ["Trainee", "Freelance"], "city": "Hamburg", "start": "1 March",
                            "skills": ["Scrum", "Budget planning", "Jira", "Stakeholder", "Excel", "Reporting", "Agile"]})
    rows = [("Nordlicht Studios", "Project manager digital products", "Hamburg", 1, "saved", "You plan releases with Scrum and Jira, own the budget planning and the reporting, and work with every stakeholder in an agile team."),
            ("Hafenwerk Example GmbH", "Projektmanager Digitalisierung (m/w/d)", "Hamburg", 2, "new", "Sie steuern Projekte mit Scrum und Jira, erstellen das Reporting in Excel und beraten die Fachbereiche."),
            ("Blueleaf Sample", "Product manager mobility", "Remote", 1, "new", "Agile product work, stakeholder interviews, reporting."),
            ("Kranich Beispiel AG", "Senior project manager events", "Hamburg", 4, "new", "Budget planning and reporting in Excel for large events."),
            ("Deichblick Demo", "Project coordinator", "Hamburg", 3, "new", "Support for project managers, Excel and Jira."),
            ("Tidewater Example", "Internship project manager assistant", "Hamburg", 2, "new", "Support our Scrum team for six months, with Jira and Excel."),
            ("Leuchtturm Beispiel GmbH", "Duales Studium BWL, Projektmanager Nachwuchs (m/w/d)", "Hamburg", 6, "new", "Sie studieren an der Hochschule und arbeiten bei uns mit Excel, Reporting und Scrum."),
            ("Elbtal Example", "Project manager logistics", "Hamburg", 12, "applied", "Agile projects, reporting and Excel."),
            ("Mooswerk Sample", "Product manager app", "Hamburg", 15, "interview", "Scrum, Jira and stakeholder workshops."),
            ("Windrose Demo", "Project manager energy", "Remote", 20, "rejected", "Budget planning and stakeholder reporting."),
            ("Sternkai Example", "Project manager software", "Hamburg", 24, "offer", "Agile team, Scrum, Jira, budget planning.")]
    mails = {"interview": ("interview", "Invitation to an interview", "Dear Alex Sample,\n\nwe would like to get to know you. Does Tuesday at 10:00 suit you?"),
             "rejected": ("rejection", "Your application", "Unfortunately we decided to continue with other candidates."),
             "applied": ("receipt", "We received your application", "Thank you for your application. You will hear from us soon."),
             "offer": ("reply", "Your offer", "We are happy to offer you the position.")}
    for company, title, place, age, status, text in rows:
        slug = company.split()[0].lower()
        j = sources.make(company, title, place, "https://example.com/jobs/" + slug, text + f"\n\nPlease send your application to jobs@{slug}.example", day(age), "Example source")
        extra = {}
        if status in mails:
            kind, subject, body = mails[status]
            extra = {"applied": day(age - 1) + " 10:00", "sent_to": j["contact"], "sent_files": ["Cover_Letter.pdf", "CV_Alex_Sample.pdf"], "letter": letters.draft(j, p, j["lang"]),
                     "messages": [{"key": slug, "from": f"{company} <jobs@{slug}.example>", "subject": subject, "at": day(age - 4) + " 09:30", "text": body, "kind": kind}]}
        store.add([{**j, **extra, "status": status, "fit": match.score(j, p)}])
    cv = {"title": "", "company": "", "location": ""}
    store.save_document("CV_Alex_Sample.pdf", letters.pdf(cv, p, "en", "This is an invented CV for the demo."))
    mail._save(provider="demo", address="alex.sample@example.com", checked=store.now())
    sources.search = lambda profile, say=print: ([], ["This is the demo: no real search is started"])
    mail.check = lambda: 0
    tablet.start = lambda port: None

    def nothing(*_):
        raise mail.NotSent("this is the demo")
    mail.send = nothing

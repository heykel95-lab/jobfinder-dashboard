# JobFinder Dashboard

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

A job search in one place, on your own computer: find jobs, see how well they fit, write the letter, apply from your own Google or Outlook mailbox, and keep track of every answer.

![Overview with open jobs, best matches and the latest answers](docs/images/overview.png)

*All pictures show the built-in demo with an invented person and invented companies.*

## Try it in a minute

With [Python 3.10 or newer](https://www.python.org/downloads/) installed:

```
git clone https://github.com/heykel95-lab/jobfinder-dashboard.git
cd jobfinder-dashboard
pip install -r requirements.txt
python -m jobfinder --demo
```

The demo needs no account, uses a temporary folder and sends nothing.

## Install it for yourself

1. Install [Python](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the installer.
2. On this page, press **Code**, then **Download ZIP**, and unpack it.
3. Start it:
   - **Windows:** double-click `start.bat`
   - **Mac and Linux:** open a terminal in the folder and run `sh start.sh`

The first start takes about a minute. Then your browser opens **http://localhost:8770**. Keep the small window open while you use JobFinder; closing it stops the program.

## Use it

1. **Profile:** enter your name, the job titles you want, your skills and your city. Add your CV as a PDF.
2. **Mailbox:** connect Google or Outlook.
3. **Jobs:** press **Search for jobs**. Open a job to see the ad and why it got its score.
4. **Apply:** press **Write the letter**, edit it, check the address and press **Send application**.
5. **Applications:** press **Check for answers** to see replies from employers.

The [step-by-step guide](docs/GUIDE.md) explains each page, both mailboxes and common problems.

| Find | Apply |
|---|---|
| ![List of jobs with scores and reasons](docs/images/jobs.png) | ![A job with its ad, letter and email form](docs/images/apply.png) |
| **Track** | **On a small screen** |
| ![Applications by status](docs/images/applications.png) | <img src="docs/images/phone.png" alt="Overview in a narrow window" width="260"> |

## What it does

- **Searches public sources:** the Jobbörse of the German employment agency (all professions), Arbeitnow, and the job boards of companies you follow (Personio, Greenhouse, Lever, Ashby, Recruitee).
- **Explains every score.** It is counted from the words in your profile, and the reasons are listed. No black box.
- **Fills in your letter template** in German or English and turns it into a PDF.
- **Sends only when you press Send,** one application at a time, from your own address.
- **Finds the answers** to your applications in your inbox and marks them as received, interview, rejection or reply. You decide about the status.

It does not fill in the application forms on employers' websites. For those jobs, open the ad, upload your documents there and set the status to Applied.

## Privacy

- Your profile, jobs and documents stay in a folder on your computer, outside this project. There is no JobFinder server and no tracking.
- Passwords and sign-in tokens are kept in the password store of your computer (Windows Credential Manager, macOS Keychain or the Linux keyring), never in a file.
- Job sources receive only your search words and your city.
- For answers, JobFinder looks at sender and subject of recent emails and opens only those that belong to an application.
- **Delete everything** on the Profile page removes it all.

## How it is built

```mermaid
flowchart LR
  B[Browser page<br>plain JavaScript] <-->|JSON, this computer only| S[server.py]
  S --> SO[sources.py] --> J[(Public job sources)]
  SO --> M[match.py<br>score and reasons]
  S --> L[letters.py<br>text and PDF]
  S --> MA[mail.py] --> G[(Google or Outlook)]
  MA --> K[(Password store)]
  S --> ST[store.py] --> F[(Your folder)]
```

Python with three libraries (requests, reportlab, keyring) and an interface without a framework or build step.

Some decisions behind it:

- **Never sent twice.** A job is marked before sending. If the connection breaks at that moment, it is shown as *Please check* and not sent again by itself.
- **Nothing gets lost.** Files are written completely and then swapped in. A damaged file stops with a message and is never overwritten with an empty one.
- **Closed to other websites.** The page listens only on this computer, checks where each request comes from and runs no inline scripts.
- **One broken source does not stop a search.** The others continue, and the page says what was missing.

Run the tests with `pip install pytest` and `python -m pytest`. They use no internet and no real mailbox, and run on Windows, macOS and Linux for every change.

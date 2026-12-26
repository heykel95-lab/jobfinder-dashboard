# JobFinder Dashboard

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

A job search in one place, on your own computer: find jobs, internships and dual study places (Duales Studium), see how well they fit, write the letter, apply from your own Google or Outlook mailbox, and keep track of every answer.

![Overview with open jobs, best matches and the latest answers](docs/images/overview.png)

*All pictures show the built-in demo with an invented person and invented companies.*

## Try it in a minute

With [Python 3.10 or newer](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads) installed:

```
git clone https://github.com/heykel95-lab/jobfinder-dashboard.git
cd jobfinder-dashboard
pip install -r requirements.txt
python -m jobfinder --demo
```

The demo needs no account, uses a temporary folder and sends nothing.

## Install it for yourself

JobFinder runs on a Windows, Mac or Linux computer. An iPad, tablet or phone can use it [through that computer](#use-it-on-an-ipad-tablet-or-phone).

You don't need to install anything first. If Python is missing, the start file downloads its own copy into the JobFinder folder.

**Windows**

1. [Download JobFinder](https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.zip), right-click the ZIP and choose **Extract all**.
2. Double-click `start.bat` in the new folder.

**Mac and Linux:** open the Terminal, paste this line and press Enter:

```
curl -L https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.tar.gz | tar xz -C ~ && sh ~/jobfinder-dashboard-main/start.sh
```

The first start takes a minute or two. Then your browser opens **http://localhost:8770** and a short tour begins. Keep the small window open while you use JobFinder; closing it stops the program. Next time, use the **JobFinder** icon on the desktop (Windows) or double-click `start.command` (Mac).

### All links in one place

| What | Where to get it | Needed for |
|---|---|---|
| JobFinder | [Download ZIP](https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.zip) | Everyone |
| Python | Comes by itself. By hand: [Windows](https://www.python.org/downloads/windows/), [Mac](https://www.python.org/downloads/macos/), [Linux](https://www.python.org/downloads/) | Only if the automatic setup fails |
| Google app password | [2-Step Verification](https://support.google.com/accounts/answer/185839), then [App passwords](https://myaccount.google.com/apppasswords) | Gmail |
| Outlook registration | [Microsoft Entra](https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade), once per copy ([steps](docs/GUIDE.md#outlook-one-time-setup)) | Outlook |
| Tailscale on the computer | [Windows](https://tailscale.com/download/windows), [Mac](https://tailscale.com/download/mac), [Linux](https://tailscale.com/download/linux) | iPad, tablet, phone |
| Tailscale on the device | [iPad and iPhone](https://apps.apple.com/app/tailscale/id1470499037), [Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn) | iPad, tablet, phone |

## Use it

A tour starts the first time you open JobFinder. It points at the right button, step by step: your profile, your mailbox, your first application, and your iPad or phone. You can stop it at any time and start it again with **Show the tour** on the Overview page.

![The tour points at the next field](docs/images/tour.png)

In short:

1. **Profile:** enter your name, the job titles you want, your skills and your city. Add your CV as a PDF.
2. **Mailbox:** connect Google or Outlook.
3. **Jobs:** press **Search for jobs**. Open a job to see the ad and why it got its score.
4. **Apply:** press **Write the letter**, edit it, check the address and press **Send application**.
5. **Applications:** press **Check for answers** to see replies from employers.

The [step-by-step guide](docs/GUIDE.md) explains each page, both mailboxes and common problems.

## Use it on an iPad, tablet or phone

JobFinder keeps running on your computer, and [Tailscale](https://tailscale.com/download) connects your own devices to it privately. It is free for personal use.

1. Install Tailscale on the computer ([Windows](https://tailscale.com/download/windows), [Mac](https://tailscale.com/download/mac), [Linux](https://tailscale.com/download/linux)) and sign in.
2. Install the Tailscale app on the [iPad or iPhone](https://apps.apple.com/app/tailscale/id1470499037) or [Android device](https://play.google.com/store/apps/details?id=com.tailscale.ipn) and sign in with the same account.
3. In JobFinder on the computer, open **Devices**, press **Connect my devices** and scan the code with the camera of the device.

The computer must be on and JobFinder running. [More details](docs/GUIDE.md#use-it-on-an-ipad-tablet-or-phone)

| Find | Apply |
|---|---|
| ![List of jobs with scores and reasons](docs/images/jobs.png) | ![A job with its ad, letter and email form](docs/images/apply.png) |
| **Track** | **On an iPad and a phone** |
| ![Applications by status](docs/images/applications.png) | <img src="docs/images/ipad.png" alt="Overview at iPad size" width="240"> <img src="docs/images/phone.png" alt="Overview at phone size" width="150"> |

## What it does

- **Searches public sources:** the Jobbörse of the German employment agency (all professions), Arbeitnow, and the job boards of companies you follow (Personio, Greenhouse, Lever, Ashby, Recruitee).
- **Finds jobs, internships and dual study places.** Tick what you want in your profile and filter the list by kind.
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
- An iPad or phone connects only when you switch it on, and only with your own Tailscale account. JobFinder never gets a public internet address.
- **Delete everything** on the Profile page removes it all.

## How it is built

```mermaid
flowchart LR
  B[Browser page<br>plain JavaScript] <-->|JSON| S[server.py]
  T[iPad or phone] <-->|Tailscale| S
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
- **Closed to other websites.** The page listens only on this computer, checks where each request comes from and runs no inline scripts. Requests from other devices are accepted only from the owner's Tailscale account.
- **One broken source does not stop a search.** The others continue, and the page says what was missing.

Run the tests with `pip install pytest` and `python -m pytest`. They use no internet and no real mailbox, and run on Windows, macOS and Linux for every change.

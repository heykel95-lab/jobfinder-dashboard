# Guide

- [Install and start](#install-and-start)
- [1. Your profile](#1-your-profile)
- [2. Your mailbox](#2-your-mailbox)
- [3. Find jobs](#3-find-jobs)
- [4. Apply](#4-apply)
- [5. Follow the answers](#5-follow-the-answers)
- [The tour](#the-tour)
- [Use it on an iPad, tablet or phone](#use-it-on-an-ipad-tablet-or-phone)
- [Outlook: one-time setup](#outlook-one-time-setup)
- [Backup, update and remove](#backup-update-and-remove)
- [If something does not work](#if-something-does-not-work)

## Install and start

| What | Where to get it | Needed for |
|---|---|---|
| JobFinder | [Download ZIP](https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.zip) | Everyone |
| Python | Comes by itself. By hand: [Windows](https://www.python.org/downloads/windows/), [Mac](https://www.python.org/downloads/macos/), [Linux](https://www.python.org/downloads/) | Only if the automatic setup fails |
| Google app password | [2-Step Verification](https://support.google.com/accounts/answer/185839), then [App passwords](https://myaccount.google.com/apppasswords) | Gmail |
| Outlook registration | [Microsoft Entra](https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade), once per copy ([steps](#outlook-one-time-setup)) | Outlook |
| Tailscale on the computer | [Windows](https://tailscale.com/download/windows), [Mac](https://tailscale.com/download/mac), [Linux](https://tailscale.com/download/linux) | iPad, tablet, phone |
| Tailscale on the device | [iPad and iPhone](https://apps.apple.com/app/tailscale/id1470499037), [Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn) | iPad, tablet, phone |

You don't need to install Python yourself. The start file uses the Python on your computer if there is one; otherwise it downloads a copy with [uv](https://docs.astral.sh/uv/), a free Python installer. Everything stays in the JobFinder folder and needs no administrator rights.

**Windows**

1. [Download JobFinder](https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.zip). Right-click the ZIP and choose **Extract all**, for example to your Documents.
2. Double-click `start.bat` in the new folder. Windows may ask whether you trust the file, because it was downloaded: press **More info**, then **Run anyway**.
3. Next time, use the **JobFinder** icon on your desktop.

**Mac and Linux**

1. Open the Terminal, paste this line and press Enter. It downloads JobFinder to your home folder and starts it:

   ```
   curl -L https://github.com/heykel95-lab/jobfinder-dashboard/archive/refs/heads/main.tar.gz | tar xz -C ~ && sh ~/jobfinder-dashboard-main/start.sh
   ```
2. Next time on a Mac, open the folder `jobfinder-dashboard-main` in your home folder and double-click `start.command`. On Linux, run `sh ~/jobfinder-dashboard-main/start.sh`.

The first start takes a minute or two and needs about 150 MB. Then your browser opens http://localhost:8770. After that it opens within a few seconds.

To look around first, start it as `.\start.bat --demo` (Windows) or `sh start.sh --demo` in a terminal. The demo uses invented data and sends nothing.

## The tour

![The tour points at the next field](images/tour.png)

The first time, JobFinder offers a tour. Press **Start the tour** and follow the orange frame: it marks the field or button to use next, and the tour moves on when a step is done.

- **Skip step** goes on without doing a step, for example when you want to connect your mailbox later.
- **End tour** stops it. **Show the tour** on the Overview page starts it again.
- If you close JobFinder in between, the tour continues at the same step.
- The tour never sends anything by itself. You press **Send application** and confirm.

## 1. Your profile

![Profile page](images/profile.png)

- **Search for:** tick jobs, internships (Praktikum), Duales Studium at companies, or several of them.
- **Job titles or fields** decide what is searched. Write one per line and add other names for the same job, in German and English.
- For internships and Duales Studium, write the field, for example `Marketing` or `Maschinenbau`. JobFinder adds "Praktikum" or "Duales Studium" to the search itself.
- **Your skills** raise the score of jobs that mention them, and the matching ones appear in your letter. List only what you can really do.
- **Words to avoid** lower the score of jobs with these words in the title.
- **Companies to follow:** paste the careers link of a company, for example `https://jobs.lever.co/company`. This works for Personio, Greenhouse, Lever, Ashby and Recruitee.
- **City and distance** are used for the employment agency search. The other sources only know the city name.
- **Letter templates:** change the text as you like. `{title}`, `{company}`, `{name}`, `{skills}` and `{start}` are filled in for each job.

Press **Save profile**, then add your CV and certificates as PDF files under **Documents**.

## 2. Your mailbox

![Mailbox page](images/mailbox.png)

**Google.** JobFinder uses an app password: a separate password for one program that you can cancel at any time.

1. Turn on [2-Step Verification](https://support.google.com/accounts/answer/185839) in your Google account.
2. Open [App passwords](https://myaccount.google.com/apppasswords), enter the name JobFinder and create one.
3. Paste your Gmail address and the 16 letters on the Mailbox page.

Accounts from a company or school may not allow app passwords.

**Outlook** (outlook.com, hotmail.com, live.com). Press **Sign in with Microsoft** and sign in on Microsoft's page. If the page says Outlook needs a setup first, see [below](#outlook-one-time-setup).

## 3. Find jobs

Press **Search for jobs**. A search takes about half a minute to two minutes.

- The number shows how well a job fits, from 0 to 100. The reasons are written below each job.
- Internships and Duales Studium places carry a label, and the list can be filtered by kind.
- **Save** keeps a job in your list, **Hide** removes it from view.
- **Add a job** is for jobs you found somewhere else.

## 4. Apply

Open a job, then:

1. Press **Write the letter** and edit the text. Add one or two sentences about why you want this job.
2. Look at it with **Preview PDF**.
3. Check the email address. It is taken from the ad when there is a clear one.
4. Choose the documents and press **Send application**.

The letter goes out as the email text and as a PDF, together with your documents.

If the employer wants its own form, press **Open the ad**, apply there and set the status to **Applied**.

## 5. Follow the answers

On **Applications**, press **Check for answers**. New emails appear with the job. JobFinder suggests what they are, but it can be wrong, so read them. Then set the status to Interview, Offer or Rejected.

## Use it on an iPad, tablet or phone

![Devices page](images/devices.png)

JobFinder can't be installed on an iPad or phone itself. It runs on your computer, and the device opens it through Tailscale, a private network between your own devices.

**On the computer**

1. Install Tailscale for [Windows](https://tailscale.com/download/windows), [Mac](https://tailscale.com/download/mac) or [Linux](https://tailscale.com/download/linux), open it and sign in. You can create an account with Google, Microsoft or Apple.
2. On Linux only, allow your user to share: `sudo tailscale set --operator=$USER`

**On the iPad, tablet or phone**

3. Install Tailscale from the [App Store](https://apps.apple.com/app/tailscale/id1470499037) (iPad, iPhone) or [Google Play](https://play.google.com/store/apps/details?id=com.tailscale.ipn) (Android).
4. Open it, sign in with **the same account** and switch it on.

**Connect**

5. In JobFinder on the computer, open **Devices** and press **Connect my devices**. The first time, a link may appear: open it and allow HTTPS and Serve for your network. JobFinder then continues by itself.
6. Scan the code with the camera of your device.
7. To open it like an app: in Safari press **Share**, then **Add to Home Screen**; in Chrome on Android open the menu and press **Add to Home screen**.

Good to know:

- The computer must be on, not asleep, and JobFinder must be running.
- Connect Outlook on the computer. Everything else works on the device too.
- Only devices signed in with your Tailscale account can open JobFinder. **Disconnect devices** ends it.
- With HTTPS switched on, the name of your computer in Tailscale appears in a public list of certificates. Rename the computer in Tailscale first if its name says something about you.

## Outlook: one-time setup

Microsoft asks for a free ID before a program may use Outlook. You create it once; after that you only sign in. The same steps are on the **Mailbox** page. It needs a Microsoft account with an Entra directory; Microsoft may ask you to create one.

1. Open [App registrations](https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade) and press **New registration**.
2. Name: `JobFinder`. Account types: the option that includes **personal Microsoft accounts**.
3. Redirect URI: choose **Public client/native (mobile & desktop)** and enter `http://localhost/oauth`.
4. Press **Register**, copy the **Application (client) ID**, paste it on the Mailbox page and press **Save ID**.
5. Press **Sign in with Microsoft** and accept the permissions.

To share your own copy with a ready ID, put it into `jobfinder/config.json`.

The ID is not a secret. It gives no access to any mailbox; each person still signs in with their own account.

## Backup, update and remove

Your data is in this folder:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\JobFinder` |
| Mac and Linux | `~/.jobfinder` |

- **Backup:** close JobFinder and copy the folder.
- **Update:** download the new version and replace the program folder. Your data is not in it.
- **Remove:** press **Delete my data** on the Profile page, then delete the program folder and the desktop icon.

To keep the data somewhere else, set `JOBFINDER_HOME` to another folder.

## If something does not work

| Problem | What helps |
|---|---|
| The setup did not finish | Check the internet connection and start again. If it still fails, install [Python](https://www.python.org/downloads/) yourself (on Windows, tick **Add python.exe to PATH**) |
| The start file asks you to unpack the ZIP | Right-click the ZIP, choose **Extract all** and start the file in the new folder |
| Google does not accept the password | Use the 16-letter app password, not your normal one |
| No jobs are found | Use shorter job titles, add variants, or increase the distance |
| A company link is not accepted | Open one of its job ads and copy that link; only the five boards above work |
| A job shows **Please check** | The connection broke while sending. Look in your Sent folder, then set the status |
| The iPad cannot open the address | Check that Tailscale is on in both places with the same account, the computer is awake and JobFinder is running |
| No password store on Linux | Install GNOME Keyring or KWallet |

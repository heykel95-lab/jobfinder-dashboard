# Guide

- [Install and start](#install-and-start)
- [1. Your profile](#1-your-profile)
- [2. Your mailbox](#2-your-mailbox)
- [3. Find jobs](#3-find-jobs)
- [4. Apply](#4-apply)
- [5. Follow the answers](#5-follow-the-answers)
- [Outlook: one-time setup](#outlook-one-time-setup)
- [Backup, update and remove](#backup-update-and-remove)
- [If something does not work](#if-something-does-not-work)

## Install and start

**Windows**

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). Tick **Add python.exe to PATH**.
2. Download JobFinder (**Code**, then **Download ZIP**) and unpack it, for example to your Documents.
3. Double-click `start.bat`. Windows may ask whether you trust the file, because it was downloaded: press **More info**, then **Run anyway**.

**Mac and Linux**

1. Install Python 3.10 or newer.
2. Download and unpack JobFinder.
3. Open a terminal in the folder and run `sh start.sh`.

Your browser opens http://localhost:8770. Next time, start it the same way; it opens within a few seconds.

To look around first, start it as `.\start.bat --demo` (Windows) or `sh start.sh --demo` in a terminal. The demo uses invented data and sends nothing.

## 1. Your profile

![Profile page](images/profile.png)

- **Job titles** decide what is searched. Write one per line and add other names for the same job, in German and English.
- **Your skills** raise the score of jobs that mention them, and the matching ones appear in your letter. List only what you can really do.
- **Words to avoid** lower the score of jobs with these words in the title.
- **Companies to follow:** paste the careers link of a company, for example `https://jobs.lever.co/company`. This works for Personio, Greenhouse, Lever, Ashby and Recruitee.
- **City and distance** are used for the employment agency search. The other sources only know the city name.
- **Letter templates:** change the text as you like. `{title}`, `{company}`, `{name}`, `{skills}` and `{start}` are filled in for each job.

Press **Save profile**, then add your CV and certificates as PDF files under **Documents**.

## 2. Your mailbox

![Mailbox page](images/mailbox.png)

**Google.** JobFinder uses an app password: a separate password for one program that you can cancel at any time.

1. Turn on [2-Step Verification](https://myaccount.google.com/signinoptions/two-step-verification) in your Google account.
2. Open [App passwords](https://myaccount.google.com/apppasswords), enter the name JobFinder and create one.
3. Paste your Gmail address and the 16 letters on the Mailbox page.

Accounts from a company or school may not allow app passwords.

**Outlook** (outlook.com, hotmail.com, live.com). Press **Sign in with Microsoft** and sign in on Microsoft's page. If the page says Outlook needs a setup first, see [below](#outlook-one-time-setup).

## 3. Find jobs

Press **Search for jobs**. A search takes about half a minute to two minutes.

- The number shows how well a job fits, from 0 to 100. The reasons are written below each job.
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

## Outlook: one-time setup

Microsoft requires every program that uses Outlook to be registered once. Whoever shares JobFinder can do this for everyone. It needs a Microsoft account with an Entra directory; Microsoft may ask you to create one.

1. Open [App registrations](https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade) and press **New registration**.
2. Name: `JobFinder`. Account types: the option that includes **personal Microsoft accounts**.
3. Redirect URI: choose **Public client/native (mobile & desktop)** and enter `http://localhost/oauth`.
4. Press **Register** and copy the **Application (client) ID**.
5. Under **API permissions**, add these delegated permissions of Microsoft Graph: `User.Read`, `Mail.ReadWrite`, `Mail.Send`, `offline_access`.
6. Paste the ID on the Mailbox page. To set it for everyone, put it into `jobfinder/config.json` instead.

The ID is not a secret. It gives no access to any mailbox; each person still signs in with their own account.

## Backup, update and remove

Your data is in this folder:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\JobFinder` |
| Mac and Linux | `~/.jobfinder` |

- **Backup:** close JobFinder and copy the folder.
- **Update:** download the new version and replace the program folder. Your data is not in it.
- **Remove:** press **Delete my data** on the Profile page, then delete the program folder.

To keep the data somewhere else, set `JOBFINDER_HOME` to another folder.

## If something does not work

| Problem | What helps |
|---|---|
| `start.bat` says Python is needed | Install Python again and tick **Add python.exe to PATH** |
| Google does not accept the password | Use the 16-letter app password, not your normal one |
| No jobs are found | Use shorter job titles, add variants, or increase the distance |
| A company link is not accepted | Open one of its job ads and copy that link; only the five boards above work |
| A job shows **Please check** | The connection broke while sending. Look in your Sent folder, then set the status |
| No password store on Linux | Install GNOME Keyring or KWallet |

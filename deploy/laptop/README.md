# SkillFit on a laptop

One command runs the whole system in a local Kubernetes cluster (minikube): Postgres, the API and web app,
the crawler CronJobs, the contacts service and the agency feed service.

## Install once

- Docker Desktop (Windows/macOS) or Docker Engine (Linux), running
- minikube, kubectl and helm
  - Windows: `winget install Kubernetes.minikube Kubernetes.kubectl Helm.Helm`
  - macOS: `brew install minikube kubectl helm`

## Run

Windows (PowerShell 7):
```
pwsh deploy\laptop\up.ps1
```
macOS / Linux:
```
deploy/laptop/up.sh
```

The script starts minikube, builds the four images inside it, creates the `jobbot-secrets` secret with fresh
random passwords the first time (they are never printed or written to disk), installs the Helm chart with
`values-laptop.yaml`, and waits for every service. Run it again after pulling new code to redeploy.

## How the pieces talk

```
web ──▶ api ──▶ Postgres (jobbot db)
         │          ▲  feed_open_jobs, feed_raises views (read-only to the feed role)
         ▼          │
      contacts ◀── feed ──▶ agencies (CSV over HTTPS, one key per customer)
   (contacts db)  (feed db)
```

Each service has its own database user. `contacts` can't open SkillFit's database, and `feed` can only read
two views in it.

## Finding agencies to sell the feed to

`python -m app.agencies find security` (weekly CronJob `agencies`) finds recruiting agencies two ways:

- **From the crawl:** job boards where many postings say "our client" or "on behalf of a confidential client"
  and that list security roles. No key needed.
- **From web search:** Brave Search API queries like "cybersecurity recruiting firm Austin". Needs the key in the
  `jobbot-search` secret (the up script asks for it once).

Agencies found by search are registered with the contacts service, whose `contacts-websites` job reads each site's
home, About, Team and Contact pages (obeying robots.txt) for names, titles, LinkedIn profile links, published emails
and how often the site talks about security. `python -m app.agencies csv` prints the sheet, keeping only agencies
whose own site is about security (or that the crawl caught posting security roles for clients).

## Emailing the agencies

Use a separate mailbox on a separate domain, not skillfit.dev: cold email that lands in spam would drag down the
sign-up and digest mail. Google Workspace on a cheap second domain works; make an app password for it.

1. `pwsh deploy\laptop\mail.ps1` (or `deploy/laptop/mail.sh`) saves the mailbox, your name and a postal address in
   the `jobbot-mail` secret. US law (CAN-SPAM) requires the postal address; a PO box is fine.
2. `kubectl -n jobbot exec deploy/feed -- python -m app.outreach draft` writes one email per agency that has a
   published address. Careers and no-reply inboxes are skipped, and nobody is drafted twice.
3. `kubectl -n jobbot exec deploy/feed -- python -m app.outreach review > drafts.csv` and read them.
4. `kubectl -n jobbot exec deploy/feed -- python -m app.outreach approve --skip 4,9` approves the rest.
5. `helm upgrade jobbot deploy/jobbot -n jobbot -f deploy/jobbot/values-laptop.yaml --reuse-values --set feed.outreachEnabled=true`
   turns on the `outreach` CronJob (Tue–Thu mornings).

Each run checks the inbox for replies first. Anyone who replies is never emailed again by the job, and replies
saying stop, unsubscribe or "not interested" are recorded as opt-outs. Then it queues one follow-up in the same
thread for anyone silent after 4 days, and sends at most 20 emails a day, 45–150 seconds apart. One bounce marks
that email failed and the run moves on. `python -m app.outreach status` shows the counts.

Replies land in your normal inbox; the job never answers them for you.

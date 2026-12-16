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

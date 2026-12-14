# SkillFit on AWS

Terraform for the AWS version of SkillFit. The Helm chart in `deploy/jobbot` is the self-hosted version.

```
Cloudflare ──tunnel──▶ ECS task (Fargate, public subnet, no inbound ports)
                         ├─ tunnel   cloudflared, dials out to Cloudflare
                         ├─ web      nginx: SPA + /api proxy to 127.0.0.1:8000
                         ├─ api      FastAPI
                         └─ migrate  alembic upgrade head, runs before api starts
                                │
                                ▼
                       RDS Postgres 16 (private subnet, reachable only from the app security group)

EventBridge Scheduler ──▶ one-off Fargate tasks: pipeline, issues, yc, digest, feedback
ECS task stops with a non-zero exit ──▶ EventBridge rule ──▶ SNS email
GitHub Actions (OIDC, no stored keys) ──▶ ECR, images tagged with the commit
```

Nothing listens on the internet: the security group has no ingress rules, and Cloudflare reaches the
site through the tunnel the task opens. Secrets live in SSM Parameter Store and are injected by ECS at start.

## Deploy

```
terraform init
terraform apply -var image_tag=$(git rev-parse --short=7 HEAD) -var app_count=1 -var jobs_enabled=true
```

State lives in an S3 bucket (versioned, encrypted, private) with S3 lock files, so any machine with AWS access can run
Terraform and two applies can't overlap. The state holds the database password: the bucket must stay private.

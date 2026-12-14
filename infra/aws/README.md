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

EventBridge Scheduler ──▶ one-off Fargate tasks: pipeline, issues, yc, funding, digest, feedback
ECS task stops with a non-zero exit ──▶ EventBridge rule ──▶ SNS email
GitHub Actions (OIDC, no stored keys) ──▶ ECR, images tagged with the commit
```

Nothing listens on the internet: the security group has no ingress rules, and Cloudflare reaches the
site through the tunnel the task opens. Secrets live in SSM Parameter Store and are injected by ECS at start.

## Deploy

Merging to `main` deploys. GitHub Actions builds both images, tags them with the commit, then the `deploy` job
waits for approval on the `production` environment. Once approved it runs `terraform plan`, refuses any plan that
would create or delete the VPC, the database or the image registries, applies, and waits until the new task is serving.
The job signs in to AWS with GitHub's OIDC token: no AWS keys are stored in GitHub, and the role only trusts jobs
running in this repo's `production` environment.

State lives in an S3 bucket (versioned, encrypted, private) with S3 lock files, so CI and any machine with AWS access
share one state and two applies can't overlap. The state holds the database password: the bucket must stay private.

### One-time setup (AWS CloudShell)

```
cat > trust.json <<'JSON'
{"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRoleWithWebIdentity",
  "Principal": {"Federated": "arn:aws:iam::481374028895:oidc-provider/token.actions.githubusercontent.com"},
  "Condition": {"StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
    "token.actions.githubusercontent.com:sub": "repo:brb2004@85084442/jobbot@1439643506:environment:production"}}}]}
JSON
aws iam create-role --role-name skillfit-github-deploy --assume-role-policy-document file://trust.json --query Role.Arn
aws iam attach-role-policy --role-name skillfit-github-deploy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess
```

Then in GitHub: an environment named `production` with yourself as required reviewer, limited to `main`, and the
repository variables `AWS_DEPLOY_ROLE_ARN` and `ALERT_EMAIL`.

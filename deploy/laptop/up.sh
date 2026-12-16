#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
NS=jobbot
TAG=${TAG:-dev}

for tool in docker minikube kubectl helm; do
  command -v "$tool" > /dev/null || { echo "missing: $tool (see deploy/laptop/README.md)"; exit 1; }
done

minikube status > /dev/null 2>&1 || minikube start --cpus 4 --memory 6g

for image in backend:api frontend:web contacts:contacts feed:feed; do
  dir=${image%%:*}; name=${image##*:}
  echo "building jobbot-$name:$TAG"
  minikube image build -t "jobbot-$name:$TAG" "$dir" > /dev/null
done

kubectl get namespace "$NS" > /dev/null 2>&1 || kubectl create namespace "$NS"
if ! kubectl -n "$NS" get secret jobbot-secrets > /dev/null 2>&1; then
  args=()
  for key in POSTGRES_PASSWORD JWT_SECRET_KEY CONTACTS_DB_PASSWORD CONTACTS_TOKEN FEED_DB_PASSWORD; do
    args+=("--from-literal=$key=$(openssl rand -hex 24)")
  done
  kubectl -n "$NS" create secret generic jobbot-secrets "${args[@]}" > /dev/null
  echo "created jobbot-secrets with fresh random values (never printed)"
fi

if ! kubectl -n "$NS" get secret jobbot-search > /dev/null 2>&1; then
  read -rsp "Brave Search API key for finding agencies (Enter to skip): " brave; echo
  [ -n "$brave" ] && kubectl -n "$NS" create secret generic jobbot-search --from-literal=BRAVE_API_KEY="$brave" > /dev/null
  unset brave
fi

helm upgrade --install jobbot deploy/jobbot -n "$NS" -f deploy/jobbot/values-laptop.yaml --set image.tag="$TAG"
for d in api web contacts feed; do kubectl -n "$NS" rollout status deploy/$d --timeout=300s; done

cat <<'MSG'

SkillFit is running on this laptop.
  Site:        kubectl -n jobbot port-forward svc/web 8080   then open http://localhost:8080
  First crawl: kubectl -n jobbot create job --from=cronjob/pipeline first-crawl
  Raises:      kubectl -n jobbot create job --from=cronjob/funding first-raises
  Feed key:    kubectl -n jobbot exec deploy/feed -- python -m app.customers add "Test agency" security
  Feed:        kubectl -n jobbot port-forward svc/feed 8200   then open http://localhost:8200/feeds/security.csv?key=...
  Agencies:    kubectl -n jobbot create job --from=cronjob/agencies find-agencies
               kubectl -n jobbot create job --from=cronjob/contacts-websites read-websites   (after find-agencies)
               kubectl -n jobbot exec deploy/feed -- python -m app.agencies csv > agencies.csv
MSG

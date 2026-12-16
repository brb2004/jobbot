$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")
$ns = "jobbot"
$tag = if ($env:TAG) { $env:TAG } else { "dev" }

foreach ($tool in "docker", "minikube", "kubectl", "helm") {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "missing: $tool (see deploy\laptop\README.md)" }
}

minikube status *> $null
if ($LASTEXITCODE -ne 0) { minikube start --cpus 4 --memory 6g }

$images = @{ backend = "api"; frontend = "web"; contacts = "contacts"; feed = "feed" }
foreach ($dir in $images.Keys) {
    Write-Host "building jobbot-$($images[$dir]):$tag"
    minikube image build -t "jobbot-$($images[$dir]):$tag" $dir | Out-Null
}

kubectl get namespace $ns *> $null
if ($LASTEXITCODE -ne 0) { kubectl create namespace $ns | Out-Null }
kubectl -n $ns get secret jobbot-secrets *> $null
if ($LASTEXITCODE -ne 0) {
    $secretArgs = foreach ($key in "POSTGRES_PASSWORD", "JWT_SECRET_KEY", "CONTACTS_DB_PASSWORD", "CONTACTS_TOKEN", "FEED_DB_PASSWORD") {
        $bytes = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(24)
        "--from-literal=$key=$([Convert]::ToHexString($bytes).ToLower())"
    }
    kubectl -n $ns create secret generic jobbot-secrets @secretArgs | Out-Null
    Write-Host "created jobbot-secrets with fresh random values (never printed)"
}

kubectl -n $ns get secret jobbot-search *> $null
if ($LASTEXITCODE -ne 0) {
    $brave = Read-Host "Brave Search API key for finding agencies (Enter to skip)" -MaskInput
    if ($brave) { kubectl -n $ns create secret generic jobbot-search "--from-literal=BRAVE_API_KEY=$brave" | Out-Null }
    Remove-Variable brave
}

helm upgrade --install jobbot deploy/jobbot -n $ns -f deploy/jobbot/values-laptop.yaml --set image.tag=$tag
foreach ($d in "api", "web", "contacts", "feed") { kubectl -n $ns rollout status deploy/$d --timeout=300s }

Write-Host @"

SkillFit is running on this laptop.
  Site:        kubectl -n jobbot port-forward svc/web 8080   then open http://localhost:8080
  First crawl: kubectl -n jobbot create job --from=cronjob/pipeline first-crawl
  Raises:      kubectl -n jobbot create job --from=cronjob/funding first-raises
  Feed key:    kubectl -n jobbot exec deploy/feed -- python -m app.customers add "Test agency" security
  Feed:        kubectl -n jobbot port-forward svc/feed 8200   then open http://localhost:8200/feeds/security.csv?key=...
  Agencies:    kubectl -n jobbot create job --from=cronjob/agencies find-agencies
               kubectl -n jobbot create job --from=cronjob/contacts-websites read-websites   (after find-agencies)
               kubectl -n jobbot exec deploy/feed -- python -m app.agencies csv > agencies.csv
"@

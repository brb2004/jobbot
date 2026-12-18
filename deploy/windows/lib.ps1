$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Store = Join-Path $env:LOCALAPPDATA "skillfit"
$SecretsFile = Join-Path $Store "secrets.dat"
$Contacts = "http://127.0.0.1:8100"
$Generated = "DB_PASSWORD", "CONTACTS_DB_PASSWORD", "CONTACTS_TOKEN", "FEED_DB_PASSWORD", "JWT_SECRET_KEY"
$MailKeys = "SMTP_HOST", "IMAP_HOST", "MAIL_USER", "MAIL_PASSWORD", "FROM_NAME", "FROM_EMAIL", "POSTAL_ADDRESS"
New-Item -ItemType Directory -Force $Store | Out-Null
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function New-Secret {
    [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32)).ToLower()
}

function Read-Secrets {
    if (-not (Test-Path $SecretsFile)) { return @{} }
    $plain = ConvertTo-SecureString (Get-Content $SecretsFile -Raw).Trim() | ConvertFrom-SecureString -AsPlainText
    return $plain | ConvertFrom-Json -AsHashtable
}

function Save-Secrets($secrets) {
    $json = $secrets | ConvertTo-Json -Compress
    ConvertTo-SecureString $json -AsPlainText -Force | ConvertFrom-SecureString | Set-Content $SecretsFile
}

function Get-PgBin {
    $psql = Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\psql.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $psql) { throw "PostgreSQL not found. Run: winget install PostgreSQL.PostgreSQL.16" }
    return $psql.DirectoryName
}

function Get-ServiceEnv([string]$service, $s) {
    $url = "postgresql+asyncpg://{0}:{1}@127.0.0.1:5432/{2}"
    $shared = @{ CONTACTS_URL = $Contacts; CONTACTS_TOKEN = $s.CONTACTS_TOKEN }
    $vars = switch ($service) {
        "backend" {
            @{ DATABASE_URL = ($url -f "jobbot", $s.DB_PASSWORD, "jobbot"); JWT_SECRET_KEY = $s.JWT_SECRET_KEY
               CONTACTS_DB_PASSWORD = $s.CONTACTS_DB_PASSWORD; FEED_DB_PASSWORD = $s.FEED_DB_PASSWORD
               EMAIL_FROM = $s.SEC_EMAIL } + $shared
        }
        "contacts" {
            @{ DATABASE_URL = ($url -f "contacts", $s.CONTACTS_DB_PASSWORD, "contacts")
               SERVICE_TOKEN = $s.CONTACTS_TOKEN; SEC_CONTACT = $s.SEC_EMAIL }
        }
        "feed" {
            $feed = @{ DATABASE_URL = ($url -f "feed", $s.FEED_DB_PASSWORD, "feed")
                       SOURCE_DATABASE_URL = ($url -f "feed", $s.FEED_DB_PASSWORD, "jobbot")
                       BRAVE_API_KEY = $s.BRAVE_API_KEY } + $shared
            foreach ($k in $MailKeys) { $feed[$k] = $s[$k] }
            $feed
        }
    }
    return $vars
}

function Get-Python([string]$service) { Join-Path $Root ".venv-$service\Scripts\python.exe" }

function Invoke-Py([string]$service, [string[]]$pyArgs) {
    $vars = Get-ServiceEnv $service (Read-Secrets)
    $vars.PYTHONUTF8 = "1"
    $saved = @{}
    foreach ($k in $vars.Keys) {
        $saved[$k] = [Environment]::GetEnvironmentVariable($k)
        [Environment]::SetEnvironmentVariable($k, [string]$vars[$k])
    }
    Push-Location (Join-Path $Root $service)
    try {
        & (Get-Python $service) @pyArgs
        if ($LASTEXITCODE -ne 0) { throw "$service failed: python $($pyArgs -join ' ')" }
    } finally {
        Pop-Location
        foreach ($k in $saved.Keys) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
    }
}

function Install-Service([string]$service) {
    $venv = Join-Path $Root ".venv-$service"
    if (-not (Test-Path $venv)) { py -3.12 -m venv $venv }
    $req = Get-Content (Join-Path $Root "$service\requirements.txt") -Raw
    $req = [regex]::Replace($req, '(?m)^uvloop==[^\n]*\n(?:[ \t][^\n]*\n)*', '')
    $tmp = Join-Path $Store "requirements-$service.txt"
    Set-Content $tmp $req
    & (Get-Python $service) -m pip install -q --require-hashes -r $tmp
    if ($LASTEXITCODE -ne 0) { throw "installing $service packages failed" }
}

function Test-Contacts {
    try { Invoke-RestMethod "$Contacts/health" -TimeoutSec 2 | Out-Null; return $true } catch { return $false }
}

function Start-Contacts {
    if (Test-Contacts) { return }
    $vars = Get-ServiceEnv "contacts" (Read-Secrets)
    $log = Join-Path $Store "contacts.log"
    Start-Process (Get-Python "contacts") -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
        "--port", "8100" -WorkingDirectory (Join-Path $Root "contacts") -Environment $vars -WindowStyle Hidden `
        -RedirectStandardError $log | Out-Null
    foreach ($i in 1..30) { if (Test-Contacts) { return }; Start-Sleep 1 }
    throw "the contacts service didn't start; see $log"
}

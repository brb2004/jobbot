#Requires -Version 7.4
param([Parameter(Mandatory)][ValidateSet("setup", "crawl", "funding", "agencies", "refresh", "mail", "outreach",
      "leads", "schedule", "probe")][string]$Command, [Parameter(ValueFromRemainingArguments)][string[]]$Rest = @())
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "lib.ps1")

function Initialize-Secrets {
    $s = Read-Secrets
    foreach ($k in $Generated) { if (-not $s[$k]) { $s[$k] = New-Secret } }
    if (-not $s.SEC_EMAIL) { $s.SEC_EMAIL = Read-Host "Your email (the SEC requires a contact address on every request)" }
    if (-not $s.ContainsKey("BRAVE_API_KEY")) {
        $s.BRAVE_API_KEY = Read-Host "Brave Search API key for finding agencies (Enter to skip)" -MaskInput
    }
    Save-Secrets $s
    return $s
}

function Initialize-Database($s) {
    $psql = Join-Path (Get-PgBin) "psql.exe"
    $env:PGPASSWORD = Read-Host "Password you gave the 'postgres' user when installing PostgreSQL" -MaskInput
    try {
        $sql = @"
DO `$`$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'jobbot') THEN CREATE ROLE jobbot LOGIN CREATEDB CREATEROLE; END IF;
END `$`$;
ALTER ROLE jobbot WITH PASSWORD '$($s.DB_PASSWORD)';
SELECT 'CREATE DATABASE jobbot OWNER jobbot' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'jobbot')\gexec
"@
        $sql | & $psql -h 127.0.0.1 -U postgres -d postgres -q -v ON_ERROR_STOP=1 | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "couldn't set up the database (wrong postgres password?)" }
    } finally { Remove-Item Env:PGPASSWORD }
}

function Invoke-Setup {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python not found. Run: winget install Python.Python.3.12" }
    $s = Initialize-Secrets
    Initialize-Database $s
    foreach ($service in "backend", "contacts", "feed") { Write-Host "installing $service"; Install-Service $service }
    Invoke-Py "backend" @("-m", "alembic", "upgrade", "head")
    Invoke-Py "backend" @("-m", "app.services.run_provision")
    Invoke-Py "contacts" @("-m", "alembic", "upgrade", "head")
    Invoke-Py "feed" @("-m", "alembic", "upgrade", "head")
    Start-Contacts
    Write-Host "SkillFit is set up. Next: .\deploy\windows\skillfit.ps1 refresh"
}

function Invoke-Mail {
    $s = Read-Secrets
    $smtp = Read-Host "SMTP host (Enter for smtp.gmail.com)"
    $imap = Read-Host "IMAP host (Enter for imap.gmail.com)"
    $s.SMTP_HOST = if ($smtp) { $smtp } else { "smtp.gmail.com" }
    $s.IMAP_HOST = if ($imap) { $imap } else { "imap.gmail.com" }
    $s.MAIL_USER = Read-Host "Mailbox login (the address you send from)"
    $s.FROM_EMAIL = $s.MAIL_USER
    $s.MAIL_PASSWORD = Read-Host "Mailbox app password" -MaskInput
    $s.FROM_NAME = Read-Host "Your name as it should appear in the From line"
    $s.POSTAL_ADDRESS = Read-Host "Postal address for the footer (the law requires one)"
    Save-Secrets $s
    Write-Host "mailbox saved, encrypted to your Windows account (never printed)"
}

function Register-Jobs {
    $script = Join-Path $PSScriptRoot "skillfit.ps1"
    $pwsh = (Get-Command pwsh).Source
    $jobs = @{
        "SkillFit refresh"  = @{ args = "refresh"; trigger = New-ScheduledTaskTrigger -Daily -At "6:13am" }
        "SkillFit outreach" = @{ args = "outreach run"; trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday, Wednesday, Thursday -At "9:41am" }
    }
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 3)
    foreach ($name in $jobs.Keys) {
        $log = Join-Path $Store "$($jobs[$name].args.Split(' ')[0]).log"
        $arg = "-NoProfile -Command `"& '$script' $($jobs[$name].args) *>> '$log'`""
        $action = New-ScheduledTaskAction -Execute $pwsh -Argument $arg
        Register-ScheduledTask $name -Action $action -Trigger $jobs[$name].trigger -Settings $settings -Force | Out-Null
        Write-Host "scheduled '$name' (log: $log)"
    }
}

switch ($Command) {
    "setup" { Invoke-Setup }
    "crawl" { Invoke-Py "backend" @("-m", "app.ingest.run_ingest") }
    "funding" { Start-Contacts; Invoke-Py "backend" @("-m", "app.ingest.run_funding"); Invoke-Py "contacts" @("-m", "app.ingest.run_formd") }
    "agencies" { Start-Contacts; Invoke-Py "feed" @("-m", "app.agencies", "find", "security"); Invoke-Py "contacts" @("-m", "app.ingest.run_website") }
    "refresh" { & $PSCommandPath crawl; & $PSCommandPath funding; & $PSCommandPath agencies }
    "mail" { Invoke-Mail }
    "outreach" { Start-Contacts; Invoke-Py "feed" (@("-m", "app.outreach") + $Rest) }
    "leads" { Start-Contacts; Invoke-Py "feed" @("-m", "app.leads", "security") }
    "schedule" { Register-Jobs }
    "probe" { Invoke-Py "backend" (@("-m", "app.ingest.run_probe") + $Rest) }
}

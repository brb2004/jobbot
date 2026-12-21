# SkillFit on Windows, without containers

For laptops where WSL/Docker won't start. Same code and commands as the cluster, run straight on Windows.

## Install once
```
winget install Python.Python.3.12 PostgreSQL.PostgreSQL.16 Microsoft.PowerShell
```
The PostgreSQL installer asks for a password for the `postgres` user. Pick one and keep it; setup asks for it once.

## Set up (PowerShell 7)
```
.\deploy\windows\skillfit.ps1 setup
```
Creates the `jobbot`, `contacts` and `feed` databases with generated passwords, installs each service in its own
virtualenv (`.venv-backend`, `.venv-contacts`, `.venv-feed`), runs the migrations and starts the contacts service.
Secrets live in `%LOCALAPPDATA%\skillfit\secrets.dat`, encrypted to your Windows account; they are never printed.

## Use
| Command | What it does |
| --- | --- |
| `skillfit.ps1 refresh` | crawl jobs, read Form D raises, find agencies and read their websites |
| `skillfit.ps1 mail` | save the sending mailbox, your name and postal address |
| `skillfit.ps1 outreach draft` | one draft per agency with a published address |
| `skillfit.ps1 outreach review > drafts.csv` | the drafts to read |
| `skillfit.ps1 outreach approve --skip 4,9` | approve all drafts except those ids |
| `skillfit.ps1 outreach run` | check replies, queue follow-ups, send up to 20 |
| `skillfit.ps1 outreach status` | counts by status |
| `skillfit.ps1 leads > leads.csv` | the security lead sheet you sell |
| `skillfit.ps1 schedule` | Task Scheduler: refresh daily 6:13am, outreach Tue–Thu 9:41am (runs late if the laptop was asleep) |

Logs from scheduled runs: `%LOCALAPPDATA%\skillfit\*.log`.

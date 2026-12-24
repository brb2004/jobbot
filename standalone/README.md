# SkillFit local comparison instance

This starts the React frontend, FastAPI backend, a new PostgreSQL database and a private development inbox on your computer. It uses 100 public sample postings. Some may have expired. No AWS access, real email delivery or production database is needed.

Use a single-user computer with Docker Compose v2 supporting --wait, Bash, OpenSSL and curl. On Windows use WSL with Docker Desktop integration enabled.

```bash
git clone --branch standalone-preview --single-branch https://github.com/brb2004/jobbot.git skillfit-preview
cd skillfit-preview
bash standalone/start.sh
```

1. Open [local SkillFit](http://localhost:18080) and sign up with a test address such as developer@example.com and a unique test password.
2. Open the [local inbox](http://localhost:18025) and click the confirmation link. Messages stay on your machine.
3. Upload a test resume with skills such as Python, FastAPI, PostgreSQL, Git and Docker. Leave locations empty because these sample rows have no location data.
4. On Resume, choose an occupation and select Compare matches. Save remembers the choice.

The launcher creates standalone/.env with random keys on first use. Keep that file alongside the database volume. To stop the instance while preserving data, run the following from the repository root.

```bash
(cd standalone && docker compose down)
```

Run the launcher again to restart. This is a local test environment. Do not expose either port publicly. The inbox is unauthenticated and the session cookie uses local HTTP. Anyone with local port access can read the test emails. Use sample data only. The production landing page and privacy text describe the hosted service. They do not describe this isolated instance. Crawling, outbound mail, backups and scheduled tasks are disabled here.

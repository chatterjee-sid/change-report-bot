# SVNIT Notice Watch Bot

Monitors `https://svnit.ac.in/web/student_notice.php` every 6 hours via GitHub Actions, detects content changes using a normalized SHA-256 hash, sends an SMTP email alert on updates, and commits the new snapshot back to the repository.

## Project Structure

```text
change-reports-bot/
├── .github/
│   └── workflows/
│       └── watch.yml          # Cron schedule (0 */6 * * *), email alert, state commit
├── src/
│   ├── config.py              # Optional local .env loader (setdefault semantics)
│   ├── monitor.py             # Fetches HTML, parses with html5lib, hashes selector text
│   └── mailer.py              # Sends SMTP email alerts from state/snapshot.json
├── state/
│   └── snapshot.json          # Last seen URL, selector, hash, timestamp, snippet
├── .env.example               # Template for local environment variables
├── .gitignore                 # Ignores .env, .venv/, __pycache__/
├── requirements.txt           # httpx, beautifulsoup4, html5lib
└── README.md
```

## Local Setup

1. Create and activate a virtual environment (Windows PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```


2. Copy `.env.example` to `.env` and fill in your SMTP credentials (for Gmail with 2-Step Verification, use a 16-character App Password):
```powershell
Copy-Item .env.example .env
```


3. Seed the baseline snapshot:
```powershell
python src/monitor.py --url "https://svnit.ac.in/web/student_notice.php" --selector "body" --init
```


4. Test email delivery:
```powershell
python src/mailer.py --state state/snapshot.json

```



## Exit Codes (`src/monitor.py`)

| Code | Meaning | Workflow Behavior |
| --- | --- | --- |
| `0` | Unchanged or initialized | No email, no commit |
| `10` | Change detected | Send email via `src/mailer.py` and commit `state/snapshot.json` |
| `1` / `2` | Fetch, selector, or config error | Fails the workflow step |

## GitHub Actions Configuration

1. **Repository Secrets** (`Settings -> Secrets and variables -> Actions`):
* `SMTP_HOST` (e.g., `smtp.gmail.com`)
* `SMTP_PORT` (e.g., `587`)
* `SMTP_USER`
* `SMTP_PASS`
* `ALERT_TO`
* `ALERT_FROM` (optional)
2. **Repository Variables** (optional overrides): `WATCH_URL`, `WATCH_SELECTOR`, `MAIL_PREFIX`.
3. **Permissions**: Ensure `.github/workflows/watch.yml` keeps `permissions: contents: write` so the runner can push `state/snapshot.json` updates.
4. Trigger a manual test run via **Actions -> Watch SVNIT Student Notices -> Run workflow**.
# SVNIT Notice Watch Bot
## change-reports-bot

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
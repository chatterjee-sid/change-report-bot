import argparse
import json
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

from config import load_dotenv_if_present

DEFAULT_STATE_PATH = Path("state/snapshot.json")


def send_update_email(state_path: Path, subject_prefix: str = "[PageWatch]") -> None:
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASS")
    recipient = os.getenv("ALERT_TO") or user
    sender = os.getenv("ALERT_FROM") or user

    missing = [k for k, v in [("SMTP_USER", user), ("SMTP_PASS", password), ("ALERT_TO", recipient)] if not v]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    snapshot = {}
    if state_path.exists():
        snapshot = json.loads(state_path.read_text(encoding="utf-8"))

    url = snapshot.get("url", "(unknown URL)")
    selector = snapshot.get("selector", "(none)")
    checked_at = snapshot.get("checked_at", "(unknown time)")
    digest = snapshot.get("hash", "")
    snippet = snapshot.get("snippet", "")

    msg = EmailMessage()
    msg["Subject"] = f"{subject_prefix} Update detected on {url}"
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(
        "\n".join(
            [
                "A change was detected on the monitored page.",
                "",
                f"URL:        {url}",
                f"Selector:   {selector}",
                f"Checked at: {checked_at}",
                f"SHA-256:    {digest}",
                "",
                "Extracted snippet:",
                snippet,
            ]
        )
    )

    with smtplib.SMTP(host, port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(user, password)
        server.send_message(msg)


def main() -> int:
    load_dotenv_if_present()
    parser = argparse.ArgumentParser(description="Send an email alert from a snapshot JSON file.")
    parser.add_argument(
        "--state",
        default=os.getenv("WATCH_STATE", str(DEFAULT_STATE_PATH)),
        help="Path to snapshot JSON file",
    )
    parser.add_argument(
        "--prefix",
        default=os.getenv("MAIL_PREFIX", "[SVNIT Notice Watch]"),
        help="Email subject prefix",
    )
    args = parser.parse_args()

    try:
        send_update_email(Path(args.state), subject_prefix=args.prefix)
    except Exception as exc:
        print(f"MAIL_ERROR: {exc}", file=sys.stderr)
        return 1

    print("EMAIL_SENT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
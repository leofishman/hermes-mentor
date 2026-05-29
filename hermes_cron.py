"""
Sets up a Hermes cron job that fires every weekday at 08:30
to send the developer their daily challenge nudge via Telegram.

Run once to register:
  python hermes_cron.py install --username TheCoderAdi

Or trigger manually:
  python hermes_cron.py run --username TheCoderAdi --week 2 --day 3
"""

import os
import sys
import json
import asyncio
import argparse
import subprocess
from datetime import datetime, date
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

DATA_DIR = Path(os.getenv("MENTOR_DATA_DIR", Path.home() / ".hermes-mentor"))



def get_current_week_day(username: str) -> tuple[int, int]:
    """
    Reads the progress file to determine which week/day to send.
    Auto-advances day each time it runs.
    """
    progress_file = DATA_DIR / f"progress_{username}.json"

    if progress_file.exists():
        progress = json.loads(progress_file.read_text())
    else:
        progress = {"week": 1, "day": 1, "started": date.today().isoformat()}

    week = progress.get("week", 1)
    day = progress.get("day",  1)

    # advance
    day += 1
    if day > 5:          # 5 working days per week
        day  = 1
        week += 1
    if week > 4:         # 4-week roadmap
        week = 4
        day  = 5

    progress.update({"week": week, "day": day, "last_sent": date.today().isoformat()})
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    progress_file.write_text(json.dumps(progress, indent=2))

    return week, day


def install_cron(username: str) -> None:
    """Adds a crontab entry: every weekday at 08:30."""
    script_path = Path(__file__).resolve()
    python_path = sys.executable
    cron_command = (
        f"30 8 * * 1-5 {python_path} {script_path} run --username {username} "
        f">> {DATA_DIR}/cron.log 2>&1"
    )

    # read existing crontab
    result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    existing = result.stdout if result.returncode == 0 else ""

    if f"hermes-mentor" in existing:
        print("  ⚠  Cron job already installed. Remove with: crontab -e")
        return

    new_crontab = existing.rstrip() + f"\n# hermes-mentor daily nudge\n{cron_command}\n"

    proc = subprocess.run(["crontab", "-"], input=new_crontab, text=True)
    if proc.returncode == 0:
        print(f"  ✓  Cron installed — fires weekdays at 08:30 for @{username}")
        print(f"  ✓  Logs → {DATA_DIR}/cron.log")
    else:
        print("  ✗  Failed to install cron — try manually:")
        print(f"     {cron_command}")


def run_nudge(username: str, week: int = None, day: int = None) -> None:
    """Fires the mentor_agent nudge command."""
    if week is None or day is None:
        week, day = get_current_week_day(username)

    script_dir = Path(__file__).parent
    agent_path = script_dir / "mentor_agent.py"

    cmd = [sys.executable, str(agent_path), "nudge", username, f"--week={week}", f"--day={day}"]
    print(f"  → Running nudge for @{username} · Week {week} Day {day}")
    subprocess.run(cmd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hermes Mentor cron manager")
    subs = parser.add_subparsers(dest="command")

    inst = subs.add_parser("install", help="Install daily cron job")
    inst.add_argument("--username", required=True)

    run = subs.add_parser("run", help="Fire nudge now")
    run.add_argument("--username", required=True)
    run.add_argument("--week", type=int, default=None)
    run.add_argument("--day",  type=int, default=None)

    args = parser.parse_args()

    if args.command == "install":
        install_cron(args.username)
    elif args.command == "run":
        run_nudge(args.username, args.week, args.day)
    else:
        parser.print_help()

"""
Hermes Mentor — Escape Tutorial Hell
=====================================
A Hermes Agent-powered mentor that:
  1. Audits your GitHub repos to find real skill gaps
  2. Generates a personalized 4-week project roadmap
  3. Sends daily challenges + hints via Telegram
  4. Learns about you across sessions via persistent memory

Author : Aditya Swayam Siddha (@TheCoderAdi)
Model  : Local LLM via Ollama (qwen2.5-coder / llama3.2)
Requires: hermes-agent, ollama, python-telegram-bot, PyGithub
"""

import os
import sys
import json
import time
import asyncio
import argparse
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Optional

import requests
from github import Github, Auth
from telegram import Bot
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()# CONFIG

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID= os.getenv("TELEGRAM_CHAT_ID","")
HERMES_MEMORY = Path(os.getenv("HERMES_MEMORY_DIR", Path.home() / ".hermes" / "memory"))
DATA_DIR = Path(os.getenv("MENTOR_DATA_DIR",   Path.home() / ".hermes-mentor"))
CF_ACCESS_CLIENT_ID = os.getenv("CF_ACCESS_CLIENT_ID", "")
CF_ACCESS_CLIENT_SECRET = os.getenv("CF_ACCESS_CLIENT_SECRET", "")

DATA_DIR.mkdir(parents=True, exist_ok=True)
HERMES_MEMORY.mkdir(parents=True, exist_ok=True)

# COLOURS (terminal)

R  = "\033[0m"
G  = "\033[92m"
Y  = "\033[93m"
C  = "\033[96m"
M  = "\033[95m"
B  = "\033[94m"
RD = "\033[91m"


def log(icon: str, msg: str, color: str = R) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  {color}{icon}  [{ts}] {msg}{R}")


# OLLAMA CLIENT

class OllamaClient:
    """Thin wrapper around Ollama's OpenAI-compatible endpoint."""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = OLLAMA_MODEL):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _get_headers(self) -> dict:
        headers = {}
        if CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET:
            headers["CF-Access-Client-Id"] = CF_ACCESS_CLIENT_ID
            headers["CF-Access-Client-Secret"] = CF_ACCESS_CLIENT_SECRET
        return headers

    def chat(self, system: str, user: str, temperature: float = 0.4) -> str:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            resp = requests.post(
                url, 
                json=payload, 
                headers=self._get_headers(), 
                timeout=180, 
                allow_redirects=False
            )
            if resp.status_code in (301, 302, 307, 308):
                log("✗", f"Ollama endpoint at {self.base_url} returned a redirect ({resp.status_code}). Are you behind a login gateway like Cloudflare Access? Try setting CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET in your .env.", RD)
                sys.exit(1)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
        except requests.exceptions.ConnectionError:
            log("✗", f"Cannot reach Ollama at {self.base_url}. Is 'ollama serve' running?", RD)
            sys.exit(1)
        except Exception as exc:
            log("✗", f"Ollama error: {exc}", RD)
            sys.exit(1)

    def ping(self) -> bool:
        try:
            r = requests.get(
                f"{self.base_url}/models", 
                headers=self._get_headers(), 
                timeout=5, 
                allow_redirects=False
            )
            if r.status_code in (301, 302, 307, 308):
                log("✗", f"Ollama endpoint at {self.base_url} returned a redirect ({r.status_code}). Are you behind a login gateway like Cloudflare Access? Try setting CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET in your .env.", RD)
                return False
            return r.status_code == 200
        except Exception:
            return False




# GITHUB AUDITOR

class GitHubAuditor:
    """
    Fetches public repos and extracts:
      - Languages used and their frequency
      - Presence of CI/CD config files
      - Presence of test directories / files
      - README quality (rough proxy for documentation habit)
      - Commit frequency (rough proxy for consistency)
    """

    CI_PATTERNS = {".github/workflows", ".circleci", ".travis.yml", "Jenkinsfile", ".gitlab-ci.yml"}
    TEST_PATTERNS = {"test", "tests", "__tests__", "spec", "specs", "__spec__"}
    TEST_FILES = {"test_", "_test.", ".test.", ".spec."}

    def __init__(self, username: str, token: str = GITHUB_TOKEN):
        self.gh = Github(auth=Auth.Token(token)) if token else Github()
        self.username = username

    def audit(self, max_repos: int = 20, repo_name: Optional[str] = None) -> dict:
        log("🔍", f"Fetching repos for @{self.username} …", C)
        user = self.gh.get_user(self.username)
        
        if repo_name:
            log("🔍", f"Targeting specific repository: {repo_name}", C)
            try:
                repos = [user.get_repo(repo_name)]
            except Exception as e:
                log("✗", f"Repository '{repo_name}' not found or inaccessible for user @{self.username}.", RD)
                sys.exit(1)
        else:
            repos = list(user.get_repos())[:max_repos]


        languages: dict[str, int] = {}
        has_ci: list[str] = []
        has_tests: list[str] = []
        no_readme: list[str] = []
        repo_meta: list[dict] = []
        total_commits = 0

        for repo in repos:
            if repo.fork:
                continue

            log("  →", f"Scanning {repo.name}", B)

            # languages
            try:
                for lang, bytes_ in repo.get_languages().items():
                    languages[lang] = languages.get(lang, 0) + bytes_
            except Exception:
                pass

            # CI/CD
            ci_found = False
            try:
                contents = {c.path for c in repo.get_contents("")}
                for pat in self.CI_PATTERNS:
                    if pat in contents or any(pat in p for p in contents):
                        ci_found = True
                        break
            except Exception:
                pass

            # Tests
            test_found = False
            try:
                for c in repo.get_contents(""):
                    name_lower = c.name.lower()
                    if name_lower in self.TEST_PATTERNS:
                        test_found = True
                    for tf in self.TEST_FILES:
                        if tf in name_lower:
                            test_found = True
            except Exception:
                pass

            # README
            has_readme = False
            try:
                repo.get_readme()
                has_readme = True
            except Exception:
                pass

            # Commits (last 30 days approximate)
            try:
                commits = repo.get_commits()
                total_commits += commits.totalCount
            except Exception:
                pass

            if ci_found:
                has_ci.append(repo.name)
            if test_found:
                has_tests.append(repo.name)
            if not has_readme:
                no_readme.append(repo.name)

            repo_meta.append({
                "name": repo.name,
                "language": repo.language,
                "stars": repo.stargazers_count,
                "has_ci": ci_found,
                "has_tests": test_found,
                "has_readme": has_readme,
                "description": repo.description or "",
            })

        top_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:6]

        result = {
            "username": self.username,
            "total_repos": len(repo_meta),
            "top_languages": [l for l, _ in top_langs],
            "has_ci": has_ci,
            "has_tests": has_tests,
            "no_readme": no_readme,
            "total_commits": total_commits,
            "repos": repo_meta,
            "audited_at": datetime.now(timezone.utc).isoformat(),
        }

        # save audit snapshot
        snap = DATA_DIR / f"audit_{self.username}_{date.today()}.json"
        snap.write_text(json.dumps(result, indent=2))
        log("✓", f"Audit saved → {snap}", G)

        return result


# ROADMAP GENERATOR

ROADMAP_SYSTEM = """
You are Hermes Mentor — a brutally honest but deeply caring senior developer mentor.
Your job is to analyse a developer's GitHub audit and produce a 4-week personalised
project roadmap that fills their REAL skill gaps — not generic tutorials.

Rules:
- Each week = 1 concrete project (not a tutorial, a REAL thing to build)
- Each project MUST close a specific identified gap
- Be specific: name files, tools, frameworks
- Keep language direct, friendly, and encouraging
- Return ONLY valid JSON — no markdown fences, no preamble

Output format (strict JSON):
{
  "developer": "<github username>",
  "summary": "<2-sentence honest skill assessment>",
  "gaps": ["gap1", "gap2", "gap3"],
  "weeks": [
    {
      "week": 1,
      "title": "<short project title>",
      "project": "<what to build, 2-3 sentences>",
      "tech": ["tech1", "tech2"],
      "closes_gap": "<which gap this closes>",
      "success_criteria": "<how they know they're done>",
      "day1_challenge": "<exact first step to take today>"
    }
  ],
  "telegram_intro": "<first message to send the developer on Telegram, warm and personal>"
}
"""

def generate_roadmap(audit: dict, llm: OllamaClient) -> dict:
    log("🧠", "Asking local LLM to generate personalised roadmap …", M)

    prompt = f"""
GitHub Audit Report
===================
Developer   : @{audit['username']}
Total repos : {audit['total_repos']}
Top languages: {', '.join(audit['top_languages'])}

Repos WITH CI/CD  : {audit['has_ci'] or 'None'}
Repos WITH tests  : {audit['has_tests'] or 'None'}
Repos WITHOUT README: {audit['no_readme'] or 'None'}
Total commits (est): {audit['total_commits']}

Repo details:
{json.dumps(audit['repos'][:8], indent=2)}

Based on this audit, generate a 4-week roadmap.
"""

    raw = llm.chat(ROADMAP_SYSTEM, prompt, temperature=0.5)

    # strip accidental markdown fences
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]

    try:
        roadmap = json.loads(raw)
    except json.JSONDecodeError:
        log("⚠", "LLM returned malformed JSON — using structured fallback", Y)
        roadmap = _fallback_roadmap(audit)

    # persist
    path = DATA_DIR / f"roadmap_{audit['username']}_{date.today()}.json"
    path.write_text(json.dumps(roadmap, indent=2))
    log("✓", f"Roadmap saved → {path}", G)

    return roadmap


def _fallback_roadmap(audit: dict) -> dict:
    """Minimal fallback if LLM JSON parse fails."""
    gaps = []
    if not audit["has_ci"]:
        gaps.append("No CI/CD pipelines found")
    if not audit["has_tests"]:
        gaps.append("No test files found")
    if len(audit["top_languages"]) < 3:
        gaps.append("Limited language diversity")
    gaps = gaps or ["No significant gaps — ready for advanced projects"]

    return {
        "developer": audit["username"],
        "summary": f"Strong in {', '.join(audit['top_languages'][:2])}. Key gaps identified below.",
        "gaps": gaps,
        "weeks": [
            {
                "week": i + 1,
                "title": f"Week {i+1} Project",
                "project": f"Build a project that addresses: {gaps[i % len(gaps)]}",
                "tech": audit["top_languages"][:2],
                "closes_gap": gaps[i % len(gaps)],
                "success_criteria": "Pushed to GitHub with passing CI",
                "day1_challenge": "Set up the project repo and write a README with the goal",
            }
            for i in range(4)
        ],
        "telegram_intro": f"Hey! I've analysed your GitHub and built your personalised roadmap. Let's close those gaps together 🚀",
    }


# MEMORY / SKILL PERSISTENCE

def save_user_memory(audit: dict, roadmap: dict) -> None:
    """
    Writes a USER.md into ~/.hermes/memory/ so Hermes Agent
    can load context about this developer in future sessions.
    """
    memory_path = HERMES_MEMORY / f"USER_{audit['username']}.md"

    content = f"""# Developer Profile — @{audit['username']}
Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}

## Skill Summary
{roadmap.get('summary', 'No summary generated.')}

## Top Languages
{', '.join(audit['top_languages'])}

## Identified Gaps
{chr(10).join(f'- {g}' for g in roadmap.get('gaps', []))}

## Current Roadmap
{chr(10).join(
    f"- Week {w['week']}: {w['title']} (closes: {w['closes_gap']})"
    for w in roadmap.get('weeks', [])
)}

## Audit Stats
- Total repos scanned : {audit['total_repos']}
- Repos with CI/CD    : {len(audit['has_ci'])}
- Repos with tests    : {len(audit['has_tests'])}
- Last audited        : {audit['audited_at']}

## Notes for Hermes
When this developer asks for help, remember their gaps and tailor suggestions
toward closing them. Celebrate wins loudly. Be direct about weaknesses.
"""

    memory_path.write_text(content)
    log("✓", f"Memory written → {memory_path}", G)


def save_skill_file(audit: dict, roadmap: dict) -> None:
    """
    Saves a reusable Hermes skill file that any Hermes instance
    can use to audit a GitHub user and generate a roadmap.
    """
    skill_path = DATA_DIR / "skills" / "github-audit-mentor.md"
    skill_path.parent.mkdir(parents=True, exist_ok=True)

    skill = f"""---
name: github-audit-mentor
version: 1.0.0
description: Audits a GitHub user's repos, identifies skill gaps, and generates a personalised 4-week learning roadmap. Sends Day 1 challenge via Telegram.
author: TheCoderAdi
tags: [github, learning, mentorship, roadmap, telegram]
---

# Skill: GitHub Audit + Mentor Roadmap

## Trigger
User says: "audit my github", "analyse my repos", "give me a learning roadmap", "what should I build next"

## Steps

### 1. GitHub Audit
```python
auditor = GitHubAuditor(username=<github_username>)
audit   = auditor.audit(max_repos=20)
```
Extracts: languages, CI/CD presence, test files, README quality, commit activity.

### 2. Roadmap Generation
```python
llm     = OllamaClient(model="qwen2.5-coder:7b")
roadmap = generate_roadmap(audit, llm)
```
Uses local Ollama LLM — no cloud API needed.

### 3. Memory Save
Writes `USER_<username>.md` to `~/.hermes/memory/` so future sessions know this developer.

### 4. Telegram Delivery
Sends intro message + Week 1 Day 1 challenge via Telegram bot.

## Memory Keys
- `USER_<username>.md` — developer profile, gaps, roadmap progress
- `audit_<username>_<date>.json` — raw GitHub audit snapshot
- `roadmap_<username>_<date>.json` — generated roadmap

## Example Output
```json
{{
  "gaps": ["No CI/CD", "No tests", "No backend code"],
  "weeks": [
    {{ "week": 1, "title": "Build a REST API", "closes_gap": "No backend code" }}
  ]
}}
```

## Last Used
{datetime.now(timezone.utc).strftime('%Y-%m-%d')} on @{audit['username']}
"""

    skill_path.write_text(skill)
    log("✓", f"Skill file saved → {skill_path}", G)


# TELEGRAM DELIVERY

async def send_telegram(message: str, token: str, chat_id: str) -> None:
    if not token or not chat_id:
        log("⚠", "Telegram not configured — skipping send (set TELEGRAM_TOKEN + TELEGRAM_CHAT_ID)", Y)
        return
    try:
        bot = Bot(token=token)
        await bot.send_message(
            chat_id=chat_id,
            text=message,
        )
        log("📬", "Telegram message sent!", G)
    except Exception as e:
        log("✗", f"Failed to send Telegram message: {e}", RD)
        log("💡", "Make sure you have initiated a chat by sending /start to your bot on Telegram, and that your TELEGRAM_CHAT_ID in .env is correct.", Y)



def build_intro_message(roadmap: dict, audit: dict) -> str:
    weeks = roadmap.get("weeks", [])
    w1    = weeks[0] if weeks else {}

    return f"""👋 *Hey @{audit['username']}!*

I've just finished auditing your GitHub. Here's what I found:

*Your gaps:*
{chr(10).join(f'  • {g}' for g in roadmap.get('gaps', [])[:3])}

*Your 4-week roadmap is ready.*

🗺️ *Week 1 starts today:*
*{w1.get('title', 'Project TBD')}*
_{w1.get('project', '')}_

✅ *Day 1 challenge:*
{w1.get('day1_challenge', 'Set up the project and push an empty repo.')}

You've got this 💪 I'll check in tomorrow morning.
"""


def build_daily_nudge(roadmap: dict, week_num: int, day_num: int, audit: dict) -> str:
    weeks = roadmap.get("weeks", [])
    week  = weeks[week_num - 1] if week_num <= len(weeks) else weeks[-1]

    return f"""☀️ *Good morning, @{audit['username']}!*

*Week {week_num} · Day {day_num} check-in*

You're working on: *{week.get('title')}*

💡 *Today's hint:*
{week.get('day1_challenge', 'Keep pushing — you got this!')}

✅ Success looks like:
_{week.get('success_criteria', 'Pushed to GitHub with a passing CI run.')}_

Reply with your repo link when you're done and I'll review it 🚀
"""


# CLI

def print_banner() -> None:
    print(f"""
{M}  ╔══════════════════════════════════════════════╗
  ║        HERMES MENTOR  v1.0.0                 ║
  ║   Escape Tutorial Hell · Built by @TheCoderAdi  ║
  ║   Powered by Hermes Agent + Ollama           ║
  ╚══════════════════════════════════════════════╝{R}
""")


def print_roadmap(roadmap: dict) -> None:
    print(f"\n{C}{'─'*55}")
    print(f"  ROADMAP FOR @{roadmap.get('developer', '?').upper()}")
    print(f"{'─'*55}{R}\n")
    print(f"  {Y}{roadmap.get('summary', '')}{R}\n")

    print(f"  {RD}Gaps identified:{R}")
    for gap in roadmap.get("gaps", []):
        print(f"    {RD}✗  {gap}{R}")

    print(f"\n  {G}Your 4-week roadmap:{R}\n")
    for week in roadmap.get("weeks", []):
        print(f"  {B}Week {week['week']} — {week['title']}{R}")
        print(f"    {week.get('project', '')}")
        print(f"    {Y}Tech   :{R} {', '.join(week.get('tech', []))}")
        print(f"    {Y}Closes :{R} {week.get('closes_gap', '')}")
        print(f"    {G}Day 1  :{R} {week.get('day1_challenge', '')}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Hermes Mentor — GitHub audit + personalised roadmap"
    )
    subparsers = parser.add_subparsers(dest="command")

    # audit command
    audit_p = subparsers.add_parser("audit", help="Audit GitHub + generate roadmap")
    audit_p.add_argument("username", help="GitHub username to audit")
    audit_p.add_argument("--model",  default=OLLAMA_MODEL, help="Ollama model name")
    audit_p.add_argument("--no-telegram", action="store_true", help="Skip Telegram message")
    audit_p.add_argument("--max-repos",  type=int, default=20)
    audit_p.add_argument("--repo",       default=None, help="Specific repository name to audit")

    # nudge command
    nudge_p = subparsers.add_parser("nudge", help="Send daily nudge via Telegram")
    nudge_p.add_argument("username")
    nudge_p.add_argument("--week", type=int, default=1)
    nudge_p.add_argument("--day",  type=int, default=1)

    # status command
    status_p = subparsers.add_parser("status", help="Show saved roadmap for a user")
    status_p.add_argument("username")

    args = parser.parse_args()

    print_banner()

    if args.command == "audit":
        # 1. Ping Ollama
        llm = OllamaClient(model=args.model)
        if not llm.ping():
            log("✗", f"Ollama not running at {OLLAMA_BASE_URL}. Run: ollama serve", RD)
            sys.exit(1)
        log("✓", f"Ollama online · model: {args.model}", G)

        # 2. GitHub audit
        auditor = GitHubAuditor(args.username)
        audit = auditor.audit(max_repos=args.max_repos, repo_name=args.repo)


        log("✓", f"Audited {audit['total_repos']} repos", G)
        log("  ", f"Top languages : {', '.join(audit['top_languages'])}", C)
        log("  ", f"Repos with CI    : {len(audit['has_ci'])}", C)
        log("  ", f"Repos with tests : {len(audit['has_tests'])}", C)

        # 3. Generate roadmap
        roadmap = generate_roadmap(audit, llm)
        print_roadmap(roadmap)

        # 4. Save memory + skill
        save_user_memory(audit, roadmap)
        save_skill_file(audit, roadmap)

        # 5. Telegram
        if not args.no_telegram:
            msg = build_intro_message(roadmap, audit)
            asyncio.run(send_telegram(msg, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID))

        log("🎉", "Done! Hermes Mentor is watching your journey.", G)

    elif args.command == "nudge":
        # Load saved roadmap
        roadmaps = sorted(DATA_DIR.glob(f"roadmap_{args.username}_*.json"), reverse=True)
        if not roadmaps:
            log("✗", f"No roadmap found for @{args.username}. Run 'audit' first.", RD)
            sys.exit(1)

        roadmap = json.loads(roadmaps[0].read_text())
        audits = sorted(DATA_DIR.glob(f"audit_{args.username}_*.json"), reverse=True)
        audit = json.loads(audits[0].read_text()) if audits else {"username": args.username}

        msg = build_daily_nudge(roadmap, args.week, args.day, audit)
        asyncio.run(send_telegram(msg, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID))
        log("📬", f"Nudge sent for Week {args.week} Day {args.day}", G)

    elif args.command == "status":
        roadmaps = sorted(DATA_DIR.glob(f"roadmap_{args.username}_*.json"), reverse=True)
        if not roadmaps:
            log("✗", f"No roadmap for @{args.username}", RD)
            sys.exit(1)
        roadmap = json.loads(roadmaps[0].read_text())
        print_roadmap(roadmap)

    else:
        parser.print_help()

if __name__ == "__main__":
    main()

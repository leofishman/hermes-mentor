---
name: github-audit-mentor
version: 1.0.0
description: >
  Audits a GitHub user's public repositories to identify real skill gaps
  (missing CI/CD, no tests, limited language diversity, etc.), then generates
  a personalised 4-week project roadmap using a local Ollama LLM.
  Delivers the roadmap intro and daily challenges via Telegram.
  Saves a persistent developer profile to ~/.hermes/memory/ for future sessions.
author: TheCoderAdi (@TheCoderAdi on GitHub)
tags: [github, learning, mentorship, roadmap, telegram, ollama, education]
trigger_phrases:
  - "audit my github"
  - "analyse my repos"
  - "what should I build next"
  - "give me a learning roadmap"
  - "I'm stuck in tutorial hell"
  - "what are my skill gaps"
requires:
  - env: GITHUB_TOKEN        (optional — higher rate limit)
  - env: TELEGRAM_TOKEN      (required for delivery)
  - env: TELEGRAM_CHAT_ID    (required for delivery)
  - service: ollama           (running on localhost:11434)
  - model: qwen2.5-coder:7b  (or any Ollama model)
---

# Skill: GitHub Audit + Mentor Roadmap

## What This Skill Does

This skill turns Hermes into a personal learning mentor. When triggered, it:

1. **Audits GitHub** — reads every public repo for languages used, CI/CD
   config files, test directories, README quality, and commit patterns.

2. **Finds real gaps** — not what you say you know, but what your code reveals.
   No CI in 14 repos? That's a gap. Zero test files? That's a gap.

3. **Generates a roadmap** — 4 concrete build projects, one per week, each
   targeted at a specific identified gap. Powered by a local Ollama LLM
   (no API keys, no cloud, no cost).

4. **Delivers via Telegram** — sends the intro message + Week 1 Day 1 challenge
   immediately. A cron job fires every weekday at 08:30 with the next nudge.

5. **Saves memory** — writes `USER_<username>.md` to `~/.hermes/memory/`
   so all future Hermes sessions know this developer's profile and gaps.

6. **Creates a skill file** — saves an updated version of this skill with the
   developer's audit results appended, enabling the GEPA learning loop.

---

## Usage

### Via Hermes Chat (natural language)
```
> Audit my GitHub and give me a personalised roadmap. My username is TheCoderAdi.
```
Hermes will invoke this skill automatically based on trigger phrases.

### Via CLI
```bash
# Full audit + roadmap + Telegram delivery
python mentor_agent.py audit TheCoderAdi

# Send today's nudge manually
python mentor_agent.py nudge TheCoderAdi --week 2 --day 3

# Show saved roadmap
python mentor_agent.py status TheCoderAdi

# Install daily cron (weekdays 08:30)
python hermes_cron.py install --username TheCoderAdi
```

---

## Environment Setup (WSL2 / Linux)

```bash
# 1. Clone the project
git clone https://github.com/TheCoderAdi/hermes-mentor
cd hermes-mentor

# 2. Install Hermes Agent
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash

# 3. Pull the LLM model
ollama pull qwen2.5-coder:7b

# 4. Configure Hermes to use Ollama
hermes model
# → Custom endpoint
# → http://localhost:11434/v1
# → (leave API key blank)
# → qwen2.5-coder:7b

# 5. Install Python dependencies
pip install PyGithub python-telegram-bot requests

# 6. Set environment variables
export GITHUB_TOKEN="ghp_..."        # optional but recommended
export TELEGRAM_TOKEN="..."          # from @BotFather
export TELEGRAM_CHAT_ID="..."        # your Telegram user/chat ID

# 7. Run!
python mentor_agent.py audit TheCoderAdi
```

---

## Hermes Agent Config (config.yaml)

```yaml
# ~/.hermes/config.yaml
llm:
  provider: custom
  base_url: http://localhost:11434/v1
  model: qwen2.5-coder:7b
  context_length: 32768
  streaming: true
  temperature: 0.4

gateway:
  platform: telegram
  token: "${TELEGRAM_TOKEN}"
  allowed_users: ["${TELEGRAM_CHAT_ID}"]

agent:
  max_iterations: 60
  tool_progress: all
  context_compression: 0.5
  session_reset: inactivity+daily

memory:
  enabled: true
  dir: ~/.hermes/memory
  search: fts5

skills:
  autoload: true
  dir: ~/.hermes-mentor/skills
```

---

## Memory Schema

After running, this skill writes two files:

### `~/.hermes/memory/USER_<username>.md`
```markdown
# Developer Profile — @TheCoderAdi
## Skill Summary
Strong React/JS developer. Critical gaps: testing, CI/CD, backend APIs.
## Top Languages
JavaScript, TypeScript, Python, CSS
## Identified Gaps
- No CI/CD pipelines found across 14 repos
- Zero test files found
- No backend API projects
## Current Roadmap
- Week 1: Build a REST API (closes: No backend code)
- Week 2: Add CI/CD with GitHub Actions (closes: No CI/CD)
...
```

### `~/.hermes-mentor/audit_<username>_<date>.json`
Raw GitHub audit snapshot — languages, repos, CI/CD status, test presence.

---

## Hermes Agentic Capabilities Used

| Capability        | How It's Used |
|-------------------|---------------|
| Tool use          | GitHub API calls, Telegram bot, Ollama inference |
| Multi-step reasoning | Audit → gap analysis → roadmap → delivery |
| Persistent memory | USER.md profile, audit snapshots, progress tracking |
| Skill learning    | This file is updated after each run (GEPA loop) |
| Cron scheduling   | Daily 08:30 weekday nudge via hermes_cron.py |
| Messaging gateway | Telegram delivery of roadmap + daily challenges |

---

## Example Output

```json
{
  "developer": "TheCoderAdi",
  "summary": "Strong frontend developer with React and TypeScript. Critical gaps in testing, CI/CD, and backend development.",
  "gaps": [
    "No CI/CD pipelines across 14 repos",
    "Zero test files found",
    "No backend/API projects"
  ],
  "weeks": [
    {
      "week": 1,
      "title": "Build a REST API from scratch",
      "project": "Build a CRUD REST API with JWT auth using FastAPI or Express. Connect it to a PostgreSQL database. No tutorials — figure it out.",
      "tech": ["FastAPI", "PostgreSQL", "JWT"],
      "closes_gap": "No backend/API projects",
      "success_criteria": "API deployed locally, endpoints tested with curl or Postman, pushed to GitHub",
      "day1_challenge": "Create the repo, init the project, and write a README that explains what the API will do before writing a single line of code."
    }
  ],
  "telegram_intro": "Hey Aditya! I've just audited your GitHub and I've got some real talk for you..."
}
```

---

## Changelog
- v1.0.0 — Initial release for Hermes Agent Challenge, May 2026

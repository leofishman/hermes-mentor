# 🧠 Hermes Mentor — Escape Tutorial Hell

> A fully local, privacy-first AI mentorship agent powered by **Hermes Agent + Ollama**.
> It audits your GitHub, finds your real skill gaps, builds a personalised 4-week project roadmap,
> and nudges you every morning on Telegram — until you actually ship something.

**Built by [Aditya Swayam Siddha](https://github.com/TheCoderAdi) · Hermes Agent Challenge 2026**

---

## 📖 Table of Contents

- [What It Does](#what-it-does)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Manual Setup — Step by Step](#manual-setup--step-by-step)
- [Setting Up Hermes Agent — Full Walkthrough](#setting-up-hermes-agent--full-walkthrough)
- [Getting Your Credentials](#getting-your-credentials)
- [Running the Agent](#running-the-agent)
- [Daily Usage](#daily-usage)
- [Two-Way Telegram Agent](#two-way-telegram-agent)
- [Restarting From Scratch](#restarting-from-scratch)
- [Difficulties Faced](#difficulties-faced)
- [Tech Stack](#tech-stack)
- [How Hermes Agent Powers This](#how-hermes-agent-powers-this)

---

## What It Does

Every developer knows tutorial hell — you watch 50 hours of videos, "know" React, then freeze when you try to build something real. Hermes Mentor fixes this.

It doesn't give you more tutorials. It looks at what you've **actually built** on GitHub, finds the gaps, and tells you exactly what to **build next** to close them.

- 🔍 **GitHub Audit** — scans all your public repos for languages, CI/CD, tests, README quality
- 🧠 **Gap Analysis** — local LLM reasons across your code to find what's actually missing
- 🗺️ **4-Week Roadmap** — real projects, each one closing a specific gap, no tutorials
- 📬 **Daily Telegram Nudges** — every weekday at 08:30, your challenge, hints if stuck, celebration when you ship
- 💬 **Two-Way Agent** — reply with your repo link and Hermes reads it, tracks progress, creates TODO tasks
- 💾 **Persistent Memory** — your developer profile saved to `~/.hermes/memory/`, improves every run
- 🔒 **100% Local & Private** — Ollama runs the LLM on your machine, nothing leaves your box

---

## How It Works

```
You run: python3 mentor_agent.py audit <username>
         │
         ▼
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   GitHub API    │────▶│  Hermes Agent    │────▶│  Ollama (local) │
│  Scans repos    │     │  Orchestrates    │     │  qwen2.5-coder  │
│  Finds gaps     │     │  tools+memory    │     │  Reasons gaps   │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                                 │
                    ┌────────────┼────────────┐
                    ▼            ▼            ▼
             ┌──────────┐ ┌──────────┐ ┌──────────┐
             │ Telegram │ │ Memory   │ │  Skill   │
             │  Bot     │ │ ~/.hermes│ │  File    │
             │ Delivers │ │ /memory/ │ │ Updated  │
             │ roadmap  │ │ USER.md  │ │ GEPA loop│
             └──────────┘ └──────────┘ └──────────┘
```

---

## Project Structure

```
hermes-mentor/
├── mentor_agent.py          ← Core agent: GitHub audit + roadmap + Telegram
├── hermes_cron.py           ← Daily nudge scheduler (weekdays 08:30)
├── requirements.txt         ← Python dependencies
├── .env.example             ← Credentials template
├── hermes-mentor.html       ← Project landing page (open in browser)
├── README.md                ← This file
├── config/
│   └── hermes-config.yaml   ← Hermes Agent config (Ollama + Telegram)
└── skills/
    └── github-audit-mentor.md  ← Reusable Hermes skill file
```

---

## Prerequisites

Before starting, make sure you have:

- **Windows with WSL2** (Ubuntu 20.04 or 22.04 recommended)
- **Python 3.9+** — check with `python3 --version`
- **curl** — check with `curl --version`
- **Git** — check with `git --version`
- **8GB+ RAM** recommended for running the local LLM
- **~6GB free disk space** for the Ollama model
- **Internet connection** for first-time downloads

---

## Manual Setup — Step by Step

Run each command one at a time. Do not skip steps.

---

### Step 1 — Install Hermes Agent

```bash
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
```

After it finishes, reload your PATH:

```bash
export PATH="$HOME/.local/bin:$PATH"
source ~/.bashrc
```

Verify:

```bash
hermes --version
```

---

### Step 2 — Run Hermes Setup Wizard

```bash
hermes setup
```

This opens an interactive wizard. See the full walkthrough below for exactly what to select at each screen.

---

### Step 3 — Run Hermes Postinstall

```bash
hermes postinstall
```

Installs Node.js, ripgrep, ffmpeg and browser support.

---

### Step 4 — Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

---

### Step 5 — Start Ollama and Pull the Model

```bash
# Always start with OLLAMA_HOST=0.0.0.0 on WSL2 to avoid connection issues
OLLAMA_HOST=0.0.0.0 ollama serve &
sleep 3

# Pull the model (~4.7GB, only needed once)
ollama pull qwen2.5-coder:7b
```

Verify:

```bash
curl http://localhost:11434/v1/models
```

Should show `qwen2.5-coder:7b` in the response.

---

### Step 6 — Fix Context Window (WSL2 Required Step)

Hermes requires 64K context minimum. After setting up Hermes with Ollama, run:

```bash
hermes config set model.context_length 65536
hermes config set model.ollama_num_ctx 65536
```

Then restart Ollama:

```bash
pkill ollama
sleep 2
OLLAMA_HOST=0.0.0.0 ollama serve &
sleep 3
```

---

### Step 7 — Clone the Project

```bash
git clone https://github.com/TheCoderAdi/hermes-mentor
cd hermes-mentor
```

---

### Step 8 — Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

---

### Step 9 — Install Python Dependencies

```bash
pip install PyGithub python-telegram-bot requests
```

---

### Step 10 — Create Your .env File

```bash
cp .env.example .env
nano .env
```

Fill in your values (see [Getting Your Credentials](#getting-your-credentials) below):

```env
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
TELEGRAM_TOKEN=xxx:AAFxxxxxxxxxxxxxxxx
TELEGRAM_CHAT_ID=your_chat_id_here
OLLAMA_MODEL=qwen2.5-coder:7b
OLLAMA_BASE_URL=http://localhost:11434/v1
MENTOR_DATA_DIR=~/.hermes-mentor
```

Save: `Ctrl+O` → `Enter` → `Ctrl+X`

---

### Step 11 — Load Environment Variables

For this session:

```bash
export $(grep -v '^#' .env | xargs)
```

Make permanent:

```bash
echo 'export $(grep -v "^#" ~/hermes-mentor/.env | xargs 2>/dev/null)' >> ~/.bashrc
source ~/.bashrc
```

---

### Step 12 — Copy Hermes Config and Skill File

```bash
mkdir -p ~/.hermes ~/.hermes/memory ~/.hermes-mentor/skills
cp config/hermes-config.yaml ~/.hermes/config.yaml
cp skills/github-audit-mentor.md ~/.hermes-mentor/skills/
```

---

### Step 13 — Verify Hermes Works

```bash
hermes
```

Type `hello` — Hermes should reply via Ollama. Type `exit` when done.

---

### Step 14 — Run Your First Audit 🎉

```bash
python3 mentor_agent.py audit TheCoderAdi
```

Replace `TheCoderAdi` with your GitHub username.

---

### Step 15 — Install Daily Nudges

```bash
python3 hermes_cron.py install --username TheCoderAdi
```

Every weekday at 08:30 you will receive a Telegram message automatically.

---

## Setting Up Hermes Agent — Full Walkthrough

When you run `hermes setup` for the first time, here is exactly what you will see and what to select:

---

### Screen 1 — Setup Type

```
How would you like to set up Hermes?
 → (●) Quick setup — provider, model & messaging (recommended)
   (○) Full setup — configure everything
```

**Select:** `Quick setup` (press Enter)

---

### Screen 2 — Select Provider

You will see a long list of providers. Scroll down and select:

```
   (○) custom (direct API)
```

Or alternatively:

```
   (○) Custom endpoint (enter URL manually)
```

**Select:** `Custom endpoint` using arrow keys, then press Enter.

---

### Screen 3 — Enter Endpoint URL

```
API base URL [e.g. https://api.example.com/v1]:
```

**Type:** `http://localhost:11434/v1` and press Enter.

```
API key [optional]:
```

**Press Enter** — leave blank, Ollama needs no key.

If Ollama is running you will see:

```
Verified endpoint via http://localhost:11434/v1/models (1 model visible)
```

This means it's working. ✅

---

### Screen 4 — API Compatibility Mode

```
Select API compatibility mode:
  1. Auto-detect [current]
  2. Chat Completions
  3. Responses / Codex
  4. Anthropic Messages
Choice [1-4]:
```

**Press Enter** to keep Auto-detect (option 1).

---

### Screen 5 — Messaging Platform

```
Connect a messaging platform?
 → (●) Set up messaging now (recommended)
   (○) Skip — set up later with 'hermes setup gateway'
```

**Select:** `Set up messaging now`

Then you will see a list of platforms:

```
 → [ ] 📱 Telegram  (not configured)
   [ ] 💼 Slack  (not configured)
   [ ] 🔐 Matrix  (not configured)
   ...many more...
```

**Press Space** on `📱 Telegram` to toggle it on, then press **Enter**.

Enter your Telegram bot token when prompted.

---

### Screen 6 — Tool Availability Summary

You will see something like:

```
◆ Tool Availability Summary
  6/10 tool categories available:
   ✓ Vision (image analysis)
   ✗ Mixture of Agents (missing OPENROUTER_API_KEY)
   ✗ Web Search & Extract (missing EXA_API_KEY ...)
   ✓ Browser Automation (Local browser)
   ✗ Image Generation (missing FAL_KEY or OPENAI_API_KEY)
   ✓ Text-to-Speech (Edge TTS)
   ✗ Skills Hub (GitHub) (missing GITHUB_TOKEN)
   ✓ Terminal/Commands
   ✓ Task Planning (todo)
   ✓ Skills (view, create, edit)
```

**This is fine.** The ✗ items are optional paid services. For Hermes Mentor you only need the ✓ items. The `missing GITHUB_TOKEN` warning is fixed when you set your `.env`.

---

### Screen 7 — Setup Complete

```
┌─────────────────────────────────────────────────────────┐
│              ✓ Setup Complete!                          │
└─────────────────────────────────────────────────────────┘
```

Now run:

```bash
source ~/.bashrc
```

---

### Important: Fix the Context Window Error

After setup, when you run `hermes` and type anything you may see:

```
❌ Ollama runtime context is too small for Hermes tool use
   Ollama loaded qwen2.5-coder:7b with only 32,768 tokens of runtime context,
   but Hermes needs at least 64,000 tokens for reliable tool use.
```

**Fix it immediately:**

```bash
hermes config set model.context_length 65536
hermes config set model.ollama_num_ctx 65536
pkill ollama && sleep 2 && OLLAMA_HOST=0.0.0.0 ollama serve &
sleep 3
hermes
```

Type `hello` — it should work now.

---

## Getting Your Credentials

### GITHUB_TOKEN

1. Go to → **https://github.com/settings/tokens**
2. Click **"Generate new token" → "Generate new token (classic)"**
3. Name it `hermes-mentor`
4. Tick scopes: ✅ `public_repo` + ✅ `read:user`
5. Click **Generate token**
6. Copy immediately — GitHub only shows it once
7. Looks like: `ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxx`

---

### TELEGRAM_TOKEN

1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Enter a display name: `Hermes Mentor`
4. Enter a username: `hermesmentor_yourname_bot`
5. BotFather replies with your token
6. Looks like: `7123456789:AAFxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

> ⚠️ After creating your bot, **search for it on Telegram and press Start** before running the agent. The bot cannot message you until you start a conversation with it first.

---

### TELEGRAM_CHAT_ID

1. Open Telegram → search **@userinfobot**
2. Send `/start`
3. It replies instantly with your Chat ID
4. Looks like: `987654321`

---

## Running the Agent

### Audit your GitHub and generate roadmap

```bash
source venv/bin/activate
python3 mentor_agent.py audit TheCoderAdi
```

### Scan more repos (default is 20)

```bash
python3 mentor_agent.py audit TheCoderAdi --max-repos 100
```

### View your saved roadmap anytime

```bash
python3 mentor_agent.py status TheCoderAdi
```

### Send today's nudge manually

```bash
python3 mentor_agent.py nudge TheCoderAdi --week 1 --day 2
```

### Re-audit after building projects

```bash
python3 mentor_agent.py audit TheCoderAdi
```

Hermes re-scans, sees what you've built, updates your memory, and generates a new roadmap.

---

## Daily Usage

After setup, your flow is automatic:

```
08:30 every weekday  →  Telegram nudge arrives automatically
You build something  →  git push to GitHub
Reply to bot         →  Hermes reads it, tracks progress, creates TODOs
Next morning         →  Hermes checks progress, sends next challenge
Repeat for 4 weeks   →  Re-audit to see how much you've grown
```

---

## Two-Way Telegram Agent

To enable Hermes to **read and reply** to your Telegram messages:

```bash
# Keep this running in a separate terminal
hermes gateway
```

Once running, message your bot on Telegram. Hermes will:

- Read your messages through Ollama
- Reply with advice, hints, and next steps
- Use its TODO tool to track your tasks
- Remember your conversation in memory

Example — send your repo link after completing a challenge:

```
You: I have built TheCoderAdi/ci-cd-demo
Hermes: Great job! I see you've created the ci-cd-demo repository.
        [Creates TODO: Configure GitHub Actions → in_progress]
        [Creates TODO: Push changes → pending]
        Make sure to add linting, testing, and build steps.
        Share your workflow file when ready 🚀
```

---

## Restarting From Scratch

If something went wrong and you want to completely wipe everything and start fresh:

### 1 — Remove Hermes Agent

```bash
rm -rf ~/.hermes
rm -f ~/.local/bin/hermes
sed -i '/hermes/d' ~/.bashrc
source ~/.bashrc
```

### 2 — Remove Ollama and Models

```bash
pkill ollama 2>/dev/null || true
sudo rm -f /usr/local/bin/ollama
rm -rf ~/.ollama
```

### 3 — Remove Hermes Mentor Data

```bash
rm -rf ~/.hermes-mentor
rm -rf ~/hermes-mentor
```

### 4 — Remove Cron Job

```bash
crontab -e
# Delete the line containing hermes-mentor, save and exit
```

### 5 — Clean ~/.bashrc

```bash
nano ~/.bashrc
# Delete the lines saying "Hermes Mentor env" and the export line below
source ~/.bashrc
```

### 6 — Reinstall from Step 1

Your `.env` credentials (GitHub token, Telegram token, Chat ID) are still valid. You do not need to regenerate them — just reinstall the tools and reuse the same values.

---

## Difficulties Faced

These are the real problems encountered while building Hermes Mentor on WSL2. If you hit them, the fixes are here.

---

### 1. Ollama connection error in Hermes (`APIConnectionError`)

**What happened:**

```
⚠️ API call failed (attempt 1/3): APIConnectionError
   Endpoint: http://localhost:11434
   Error: Connection error.
```

**Why it happens:** WSL2 sometimes cannot reach `localhost` properly when Ollama binds only to `127.0.0.1`.

**Fix:**

```bash
# Always start Ollama with explicit host binding on WSL2
pkill ollama
OLLAMA_HOST=0.0.0.0 ollama serve &
```

Also update Hermes to use `127.0.0.1` instead of `localhost`:

```bash
hermes setup model
# Set URL to: http://127.0.0.1:11434/v1
```

Make it permanent:

```bash
echo 'export OLLAMA_HOST=0.0.0.0' >> ~/.bashrc
source ~/.bashrc
```

---

### 2. Context window too small error

**What happened:**

```
Failed to initialize agent: Model qwen2.5-coder:7b has a context window
of 32,768 tokens, which is below the minimum 64,000 required by Hermes Agent.
```

**Why it happens:** Hermes requires 64K context for tool use. `qwen2.5-coder:7b` reports 32K by default.

**Fix:**

```bash
hermes config set model.context_length 65536
hermes config set model.ollama_num_ctx 65536
pkill ollama && sleep 2 && OLLAMA_HOST=0.0.0.0 ollama serve &
```

---

### 3. Telegram `TimedOut` error on first run

**What happened:**

```
telegram.error.TimedOut: Timed out
```

**Why it happens:** Two possible causes:

- You hadn't pressed **Start** on your bot before running the agent
- WSL2 network timeout on the Telegram API call

**Fix 1 — Start your bot first:**
Open Telegram, find your bot by username, press **Start**.

**Fix 2 — Add timeout to the send function** in `mentor_agent.py`:

```python
from telegram.request import HTTPXRequest
request = HTTPXRequest(read_timeout=60, connect_timeout=60)
bot = Bot(token=token, request=request)
```

---

### 4. Hermes setup wizard — long provider list confusion

**What happened:** Running `hermes setup` showed 40+ providers and it was unclear which one to pick for Ollama.

**Fix:** Scroll all the way down to find `Custom endpoint (enter URL manually)` and select that. Enter `http://localhost:11434/v1` as the URL. Ollama will be verified automatically if it's running.

---

### 5. `hermes gateway` showing raw JSON in Telegram

**What happened:** When Hermes replied via Telegram it sometimes showed raw JSON like:

```
{"name": "text_to_speech", "arguments": {"text": "Great job..."}}
```

**Why it happens:** Hermes tried to use the `text_to_speech` tool but `FAL_KEY` is not configured so it fell back to printing the raw tool call.

**Fix:** This is cosmetic only — the agent intelligence is fully working. To suppress it, add to `~/.hermes/.env`:

```
FAL_KEY=disabled
```

Or simply ignore it — the text content inside the JSON is Hermes' actual reply.

---

## Tech Stack

| Layer               | Tool                                       |
| ------------------- | ------------------------------------------ |
| Agent orchestration | Hermes Agent (NousResearch)                |
| Local LLM inference | Ollama — qwen2.5-coder:7b                  |
| GitHub data         | PyGithub (GitHub REST API v3)              |
| Messaging           | python-telegram-bot (Telegram Bot API)     |
| Scheduling          | Hermes cron + Linux crontab                |
| Persistent memory   | Hermes memory (~/.hermes/memory/)          |
| Skill system        | Hermes skill files (agentskills.io format) |
| Environment         | WSL2 (Windows Subsystem for Linux)         |
| Language            | Python 3.12                                |

---

## How Hermes Agent Powers This

**Persistent Memory** — After every audit, `USER_<username>.md` is written to `~/.hermes/memory/`. Hermes loads this at the start of every future session — it already knows your skill level, active roadmap week, and past struggles.

**Skill Learning (GEPA Loop)** — The `github-audit-mentor.md` skill file gets updated after every run via Hermes' Generate-Evaluate-Patch-Apply loop, making it more accurate over time.

**Cron Scheduling** — A weekday 08:30 cron job auto-advances your roadmap day and fires the right Telegram nudge every morning. Fully autonomous after setup.

**Two-Way Telegram Gateway** — Run `hermes gateway` and your bot becomes a live conversational agent. It reads your messages, replies with advice, uses the TODO tool to track tasks, and remembers everything.

**Multi-Step Agentic Reasoning** — The full loop: fetch repos → extract signals → identify gaps → generate targeted projects → deliver → save memory → update skill → listen for replies → track progress. Each step informs the next.

**Local LLM via Ollama** — The entire reasoning layer runs on your machine. No API keys. No billing. No data leaves your WSL2 box.

---

_Built with ❤️ by [Aditya Swayam Siddha](https://github.com/TheCoderAdi) · Hermes Agent Challenge 2026_

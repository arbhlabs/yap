# Yap

**One command. Then just yap.**

![Yap setup menu](docs/assets/yap-hero.svg)

[![CI](https://github.com/arbhlabs/yap/actions/workflows/ci.yml/badge.svg)](https://github.com/arbhlabs/yap/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/arbhlabs/yap?color=f97316)](https://github.com/arbhlabs/yap/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-f59e0b)](LICENSE)
[![Windows 10 / 11](https://img.shields.io/badge/Windows-10%20%7C%2011-1e293b)](#quick-start-windows)
[![Ubuntu / Linux](https://img.shields.io/badge/Linux-Ubuntu-E95420)](#quick-start-ubuntu--linux--macos)
[![macOS](https://img.shields.io/badge/macOS-13%2B-111827)](#quick-start-ubuntu--linux--macos)

Yap sets up an AI coding agent you can talk to — **Codex**, **Claude Code**, or **Freebuff** — in one command.
It asks your name and your work once, so the agent **remembers you**. It sets up your Brain folder, shared skills, safe rules and checkpoints, helps you sign in, and then you just start talking.
No coding, no config files, no setup skills needed.

> **New in v1.3.0:** Yap is now a skill-pack monorepo. Every skill lives in `skills/` with a version manifest and validated packs (`core`, `consequence`, `intuitivity`, `no-rage-bait`). One command installs all skills or only the packs you pick. New: `yap sync` (validate, commit, rebase, push your workflow clone), `yap update`, `yap check`, a post-commit auto-sync hook, and auto-update from `main`. See the [changelog](CHANGELOG.md).

---

## Ubuntu quick start (one command)

For a new Ubuntu computer. You do **not** need to clone anything, and you need **no paid API key**.

1. Press **Ctrl+Alt+T** to open a terminal.
2. Copy this whole line, paste it into the terminal, and press **Enter**:

```bash
bash -c 'f=$(mktemp); trap "rm -f \"$f\"" EXIT; (curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/ubuntu.sh -o "$f" || wget -qO "$f" https://raw.githubusercontent.com/arbhlabs/yap/main/ubuntu.sh) || { echo "Could not download Yap. Check your internet connection."; exit 1; }; bash "$f"'
```

3. If Ubuntu asks for your password, type it and press **Enter**. The installer uses it only to add missing tools (Python, Node.js, git, or curl).
4. Wait a few minutes. The installer downloads Yap, installs Freebuff for your user, and prepares your Brain folder and first project.
5. If it asks **"Open VibeLobby in your browser too? [y/N]"**, press **Y** and **Enter** to open the optional browser chat, or press **Enter** to skip.
6. Freebuff starts automatically. Follow the **Freebuff sign-in prompt** in the terminal. That is the only account step.

After that, open any terminal and type `yap` to see the menu, or `yap lobby` to open VibeLobby again. Yap updates install by themselves when you open a terminal. You do not need to run this command again.

**What the installer sets up:** Yap rules and skills, Freebuff (user-local npm install, never `sudo npm`), a Markdown Brain at `~/YapBrain`, a first project folder at `~/Projects/first-project`, and a quiet automatic updater. It keeps existing files, Freebuff settings, and your Brain notes. It is safe to run the same command again.

---

## See it in action

<table>
<tr>
<td width="50%">
<img src="docs/assets/yap-demo.gif" alt="Yap launch reel" width="300">
<br><a href="docs/assets/yap-demo.mp4">Watch the launch reel with sound (31 s)</a>
</td>
<td width="50%">
<img src="docs/assets/yap-save-point.gif" alt="Yap save point reel" width="300">
<br><a href="docs/assets/yap-save-point.mp4">Watch the save point video with sound (24 s)</a>
</td>
</tr>
</table>

---

## Quick start (Windows)

1. Click **Start**, type **PowerShell**, and open it. A normal window is fine.
2. Copy this line, paste it into PowerShell, and press **Enter**:

```powershell
irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
```

3. Windows asks **"Do you want to allow this app to make changes?"** Click **Yes**.
   Yap needs Administrator rights once to install tools. It makes no other system changes.
4. A dark menu opens. Keep **Codex** and **Claude Code** ticked, or pick **Freebuff** (or more than one), and press **Enter**.
5. On the next screen, keep **Brain: Obsidian vault** (Yap installs Obsidian if you do not have it), password help and voice tips, then press **Enter**.
6. Tell Yap about you: your name, what you do, and what you want help with. Press **Enter** through the fields. (You can leave any field empty.)
7. Yap installs everything. Wait a few minutes the first time.
8. On the last screen, pick your agent (for example **Start Freebuff now**) and press **Enter**.
9. If the agent asks you to sign in, a **browser window opens**. Finish there, then come back to the PowerShell window.
10. Inside the agent, press **Win+H**, say what you want, and press **Enter** to send.

That's it. From then on, type `yap` in any PowerShell window to open the menu again.

> **No microphone?** You can type your message and press Enter. Voice is a shortcut, not a requirement.

---

## Quick start (Linux / macOS, main branch)

1. Open a terminal.
2. Copy this line, paste it, and press **Enter**:

```bash
curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.sh | bash
```

3. If Ubuntu asks for your password, type it and press **Enter**. Yap uses this once to install **Python**, **Node.js** and **git** when they are missing.
4. A dark menu opens. Untick Codex/Claude Code if you only want **Freebuff**, or pick the agents you want, and press **Enter**.
5. Keep **Brain: simple folder** (or **Obsidian vault** if you use Obsidian), then press **Enter**.
6. Tell Yap about you: your name, what you do, and what you want help with. Press **Enter** through the fields. (You can leave any field empty.)
7. Yap installs the agents, rules, shared skills and your Brain folder.
8. On the last screen, pick **Start Freebuff now** (or your agent) and press **Enter**.
9. On first start, Freebuff asks you to sign in. Follow the link or prompt it shows.
10. Type your message and press **Enter**. On Ubuntu, voice is not built in the same way as Windows: type your message, or turn on your desktop's dictation shortcut.

That's it. Open a new terminal and type `yap` to open the menu again.

**What "Freebuff on Linux" means here:** Yap installs the **Freebuff terminal app** (`freebuff`, from npm) and sets up its rules at `~/.AGENTS.md`, shared skills at `~/.agents/skills/`, your Brain folder, and checkpoint commands. Freebuff Desktop is a separate app; on Ubuntu you use Freebuff in the terminal.

> **macOS:** the same command works. Yap uses Homebrew for missing tools when it is installed. Type your message or use macOS dictation (press the microphone key or Fn twice, depending on your settings).

> **No microphone?** You can always type your message and press Enter. Voice is a shortcut, not a requirement.

---

## Install with your AI agent (Windows, macOS or Linux)

Already have an agent with terminal access? Paste this prompt into it instead of using the one-liner. It also works for a beginner whose agent is already running on a fresh Ubuntu laptop:

```text
Install Yap from https://github.com/arbhlabs/yap for my current environment. Detect my OS and my already-installed agent. On Windows, use the official one-liner (irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex). On macOS or Linux, use the official one-liner (curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.sh | bash). If the one-liner cannot run, clone the repository to a persistent local folder and use bootstrap.ps1 on Windows or bootstrap.sh on macOS/Linux, or run the repository's installer with the right options. Keep my existing files and settings. Preview with dry-run first where possible. Install with Freebuff (or the clients I choose) and a Brain folder: use Obsidian if I already use it, otherwise a Markdown Brain. Run the repository's doctor check and report what actually installed. If my system or agent is unsupported, explain that clearly and use only the portable rules and skills if they are compatible, preserving my existing configuration. Do not change models, expose secrets, or overwrite unrelated settings.
```

---

## Your agent knows you

On first run Yap asks three short questions and saves the answers on your computer in the Brain folder:

- `Rules/About me.md` — your name, work, what you want help with, your agents, your password manager.
- `BRAIN_CONTEXT.md` — a short summary your agent reads on the first message of every chat.
- `Projects/Start here.md` — first things to try.

Every agent gets one strong rule: on the first message of every new chat, before it replies, it opens `BRAIN_CONTEXT.md` and `Rules/About me.md` in your Brain folder. You do not need to tell it to read your Brain. So a new chat can start with a normal question:

> "Help me plan my next task and ask for the details you need."

**To change what the agent knows:** open `YapBrain` (or `YapVault` in Obsidian) and edit `Rules/About me.md`. Changes apply to the next chat.

---

## Freebuff setup from Yap

Yap supports Freebuff on **Windows and Linux** (and macOS), using the Freebuff terminal app from npm. You can pick Freebuff alone or next to Codex and Claude Code in the setup menu.

What Yap sets up for **Freebuff**:

- **Rules** at `~/.AGENTS.md` — the first-message Brain rule, concise replies, verify-before-done, no secrets in the Brain, and checkpoint steps. Existing text is kept between markers.
- **Shared lazy skills** at `~/.agents/skills/` — Codex and Freebuff use the same folder. Agents load only the skill a task needs.
- **Checkpoint save and restore** with `scripts/checkpoint.py` — save a short note before `/compact`, handoff or the end of a session; restore it once when the next chat continues the task.
- **Brain first** — every new chat opens your Brain before replying.

Freebuff limits that Yap cannot change:

- Yap does **not** write a fake auto-compact key. Freebuff has no documented user key for a 180K auto-compact threshold and compacts near 80% of the selected model's context window.
- Freebuff SDK hooks are not supported, so Yap installs **no hooks** for Freebuff. Checkpoints are a rule and an agent action.
- On **Freebuff Desktop**, project instructions are off by default. Turn them on in Desktop settings if you want a project's own `AGENTS.md` to apply.

Details: [docs/freebuff.md](docs/freebuff.md).

---

## Signing in

You need an account for the agent you pick:

- **Freebuff:** start `freebuff` (or pick **Start Freebuff now** in Yap) and follow its sign-in prompt. Freebuff manages its own login.
- **Codex:** a **ChatGPT account** (OpenAI). Sign in at `codex login`, or from Yap.
- **Claude Code:** a **Claude account** (Claude Pro, Max, Team or Console). Sign in at `claude auth login`, or from Yap.

Both Codex and Claude Code open a browser window and accept **Google sign-in**.

- **Browser does not open:** copy the link from the terminal into your browser.
- **The browser shows a code instead of returning:** paste the code into the terminal.
- **Try again later:** type `yap signin codex` or `yap signin claude`.
- **Still stuck:** `codex login --device-auth` signs in with a link and a one-time code on your phone.

---

## What to say first

Talk to your agent the way you would brief a new engineer. Give it the details you have.

| You want to… | Try saying… |
|---|---|
| Check a design | "Help me plan a tolerance stack-up for this bracket. Here are the dimensions: …" |
| Write a risk file | "Draft a risk analysis table for a catheter hub using ISO 14971 categories. Ask me for anything missing." |
| Research a topic | "Research FDA guidance on sterilization of reusable devices. Summarize the key points and link the sources." |
| Fix a macro | "Write a SolidWorks macro that exports every open drawing to PDF in one folder." |
| Understand an error | "Explain this error message and tell me how to fix it: …" |
| Think it through | "Ask me five questions about this problem before you suggest a solution." |
| Continue yesterday's work | "Read my Brain and tell me where we stopped. Then continue with the next step." |

**Tip:** Paste drawing notes, dimensions, or error text. The agent cannot see your screen unless you show it or describe it.

---

## Which agent should I pick?

| Agent | Best for | Notes |
|---|---|---|
| **Freebuff** | A terminal agent with desktop and terminal options; good first choice if you want one agent | Installed from npm as `freebuff`; Yap sets its rules and shared skills |
| **Codex** (OpenAI) | Quick edits, macros, everyday questions, fast drafts | Fast and budget friendly |
| **Claude Code** (Anthropic) | Careful engineering analysis, long documents, risk files, research | Stronger on hard problems |

Yap ticks **Codex** and **Claude Code** by default on a fresh machine. Untick them and tick **Freebuff** if you want Freebuff only. You can change the selection any time with `yap`.

---

## What Yap sets up

- **The agent app itself** — installs Codex, Claude Code, and/or Freebuff with npm, installing Node.js when needed.
- **A shared rulebook** — every agent gets the same short rules: read your Brain before its first reply, stay concise, check its own work, never store secrets, and stop instead of retrying a failing approach forever.
- **16 reusable skills in 4 packs** — the 13 core workflow skills (planning, debugging, code review, design, verification, checkpoints and more) plus three packs you can add with one flag: **Consequence** (ship gate, points, ledger), **Intuitivity** (controls that work without thinking) and **No Rage Bait** (pre-send checklist, lint and hook). Agents load only the skill a task needs.
- **A Brain folder** — a plain folder of notes (`YapBrain`, or `YapVault` if you use Obsidian). Yap fills in `Rules/About me.md` during setup. Your agent reads the Brain on the first message of every chat, before it replies, so your projects, rules and decisions carry over without being told.
- **Obsidian, ready to open** — on Windows, if you pick the Obsidian option, Yap installs Obsidian when missing, creates `YapVault`, and adds it to Obsidian's vault list. On Linux/macOS, Yap creates `YapVault` and registers it when Obsidian is installed, or you can use a simple Markdown Brain.
- **Password help (optional)** — Yap never saves passwords in the Brain. If you keep the Password helper on, Yap uses your existing password manager (Bitwarden, 1Password or KeePassXC) or installs free **Bitwarden** when it can, and writes safe password steps to `Playbooks/Passwords.md`.
- **Sign-in help** — the ready screen checks whether Codex or Claude Code is signed in and walks you through the browser sign-in. Freebuff handles its own first-run sign-in.
- **Checkpoints** — short save points so a new chat can pick up where the last one stopped.
- **A `yap` command** — type `yap` to reopen the menu, `yap talk` to start your agent, `yap signin` to sign in, `yap doctor` to check health.

Every change is backed up first. Yap never deletes unrelated files, and uninstalling keeps your Brain folder.

---

## Skills and packs

Every skill is a folder under `skills/` with a `SKILL.md` and, where needed, its own templates, scripts or hooks. `skills-manifest.json` pins each skill's version and pack; `packs/skill-packs.json` maps packs to skills. `scripts/validate_skills.py` checks all of it in CI and before every sync.

| Pack | Skills | What it gives you |
|---|---|---|
| `core` | 13 workflow skills | Checkpoints, plans, debugging, code review, design, verification, clean copy, sourcing, captions |
| `consequence` | `skills/consequences` | Ship gate plus runner and checklist, points and consequence ladder, Brain/Obsidian ledger integration |
| `intuitivity` | `skills/intuitivity` | Safe, musical controls at every edge; one button, one meaning; every controller a peer |
| `no-rage-bait` | `skills/no-rage-bait` | Pre-send checklist, `lint-reply.mjs` and a Claude Code Stop hook |

`--packs all` (the default) installs all 16 skills. `--packs core` installs only the core 13. Any comma list works, for example `--packs core,consequence,no-rage-bait`.

## When the agent gets stuck

Long chats, vague questions, or the wrong model can make an agent go in circles. Try these in order:

1. **Start a new chat.** Long chats fill up. One clear sentence in a fresh chat often fixes it.
2. **Ask for a summary first.** Say: *"Summarize what we know in five bullet points. Do not solve anything yet."* Then start a new chat with that summary.
3. **Make the question smaller.** Ask for one step at a time.
4. **Switch the model.** Hard engineering work → strongest model (Claude Code). Simple edits → fast, cheaper model (Codex). If a model fails twice, change model or effort — do not repeat the same prompt.
5. **Show it the data.** Paste the drawing notes, dimensions, or the exact error text.
6. **Save the good parts.** Say: *"Write the decisions we made into my Brain folder."*

Yap also gives the agent a rule for this, and a copy of these steps lives in your Brain folder (`Playbooks/when-stuck.md`).

---

## Every day

| Task | Do this |
|---|---|
| Open the setup menu | Type `yap` |
| Start your agent and talk | Type `yap talk`, then press **Win+H** on Windows (or type on Linux/macOS) |
| Sign in to Codex or Claude Code | Type `yap signin codex` or `yap signin claude` |
| Check that everything works | Type `yap doctor` |
| Change what the agent knows about you | Open `YapBrain` (or `YapVault`) → `Rules/About me.md` |
| Open your Brain folder | Type `yap`, pick **Open my Brain folder** (or **Open my Brain in Obsidian**) |
| Update Yap and your agents | Yap updates by itself: on Windows a quiet check runs at sign-in, on Linux/macOS a terminal hook runs it. To check now, run `yap update` (on Linux/macOS also `yap-update-check --force`) |
| Save and push edits to your Yap clone | Run `yap sync` (or install the post-commit hook once with `yap sync --install-hook`) |
| Check skills, privacy and tests | Run `yap check` |
| Remove Yap (keeps your Brain) | Type `yap uninstall` |

---

## Privacy and safety

- Yap runs on your computer. It has no server, no account and no telemetry.
- Your prompts, your Brain and your About me answers stay on your computer. Sign-in is handled by your agent directly in your browser.
- Yap never stores passwords. The optional password helper installs or uses a real password manager (Bitwarden, 1Password or KeePassXC) and tells the agent never to ask for a password in chat.
- Never put passwords, API keys or patient data in the Brain folder. Yap redacts common secret patterns in checkpoints, but it cannot catch everything.
- Every file edit is backed up and recorded in a SHA-256 manifest, so `yap uninstall` can restore your original settings.
- Yap is an independent open-source project under the [MIT License](LICENSE). It is **not affiliated with, endorsed by, or sponsored by** Anthropic, OpenAI, Freebuff, GitHub, Google, or Obsidian.

---

## For developers

### Command line

```bash
# Windows, from a clone: the same terminal menu
.\yap.ps1

# macOS / Linux, from a clone: the same terminal menu
./bootstrap.sh --no-launch
python3 scripts/yap_tui.py

# macOS / Linux one-line installer options
curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.sh | bash -s -- --dry-run

# Non-interactive install (used by the TUI and by automation)
python scripts/install_core.py --dry-run --clients codex,claude,freebuff --brain markdown
python scripts/install_core.py --clients codex,claude,freebuff --brain obsidian
python scripts/yap.py doctor --json
python scripts/yap.py signin codex --dry-run
python scripts/install_core.py --uninstall
python scripts/install_core.py --rollback "$HOME/.yap/manifests/<timestamp>.json"
```

`scripts/install_core.py` accepts `--dry-run`, `--profile-root`, `--brain obsidian|markdown|none`, `--clients auto|codex,claude,freebuff,copilot,antigravity`, `--packs all|core|consequence|intuitivity|no-rage-bait` (comma-separated packs allowed; default `all`), `--private-skills <path>`, `--no-hooks`, `--uninstall`, `--rollback <manifest>`, and `--json`. Skill folders are copied whole, so templates, scripts and hooks ship with their skill.

```bash
# Validate the manifest, packs and every SKILL.md
python scripts/validate_skills.py
python scripts/validate_skills.py --list

# Install only the core workflow skills plus Consequence
python scripts/yap.py install --clients claude,codex --brain markdown --packs core,consequence

# Sync your workflow clone: validate -> commit -> pull --rebase -> push
python scripts/yap.py sync                 # full gate (skills, privacy, tests)
python scripts/yap.py sync --dry-run
python scripts/yap.py sync --install-hook  # push automatically after every commit in this clone
python scripts/yap.py sync --uninstall-hook
python scripts/yap.py check                # validation gate only
python scripts/yap.py update               # check GitHub now and install the latest Yap
```

`scripts/yap_setup.py` plans and installs the agent apps (`@openai/codex`, `@anthropic-ai/claude-code`, `freebuff`) with `npm install -g`, using winget on Windows, or apt-get/dnf/pacman/zypper/brew on Linux and macOS, when Node.js is missing. `yap plan --json` prints the plan without touching anything.

### Compatibility

| Client | Rules | Lazy skills | Lifecycle hooks | Status |
|---|---|---|---|---|
| **Codex** | `~/.codex/AGENTS.md` | `~/.agents/skills/` | N/A | Tested on synthetic profiles |
| **Claude Code** | `~/.claude/CLAUDE.md` | `~/.claude/skills/` | Optional `yapHooks` entry in `~/.claude/settings.json` | Tested on synthetic profiles |
| **Freebuff (Desktop + CLI)** | `~/.AGENTS.md` | `~/.agents/skills/` (shared) | Not supported; portable `scripts/checkpoint.py` instead | Tested on synthetic profiles; CLI package supports Windows, macOS and Linux |
| **GitHub Copilot** | Plugin manifest | Via plugin dir | `copilot_hook.py` | Tested on synthetic profiles |
| **Antigravity** | `~/.gemini/GEMINI.md` | `~/.gemini/config/skills.json` | `agy_hook.py` | Tested on synthetic profiles |

Rules are merged between `<!-- YAP:START -->` and `<!-- YAP:END -->` markers. Unrelated settings in your files stay intact. See [docs/compatibility.md](docs/compatibility.md) for details.

### Repository layout

```text
yap/
  bootstrap.ps1            One-line Windows bootstrapper (elevates, downloads, finds Python, opens the menu)
  bootstrap.sh             One-line macOS/Linux bootstrapper (installs missing tools, downloads, opens the menu)
  yap.ps1                  `yap` launcher for a local Windows clone
  scripts/
    yap_tui.py             Terminal GUI (stdlib only): agents -> options -> about you -> install -> done
    yap.py                 `yap` command: menu, talk, signin, doctor, install, plan, update, sync, check
    yap_sync.py            Safe sync helper: validation gate, commit, rebase, push, post-commit hook, sign-in task
    validate_skills.py     Manifest, pack and SKILL.md frontmatter validator
    yap_autoupdate.py      Quiet background updater from GitHub (main by default; tags work too)
    yap_setup.py           Agent app installs, sign-in checks, Obsidian/Bitwarden detection, streaming commands
    yap_onboard.py         Writes Rules/About me.md, updates BRAIN_CONTEXT.md, registers the Obsidian vault
    install_core.py        Transactional installer, rollback, uninstall
    checkpoint.py          Portable checkpoint save / restore-once CLI
    doctor.py              Health check (human + JSON)
    sanitize_report.py     Strict privacy and credential scanner (git-aware: skips gitignored local files)
  skills/                  Every skill as a self-contained folder with SKILL.md and its templates, scripts or hooks
  packs/skill-packs.json   Pack registry: core (default), consequence, intuitivity, no-rage-bait
  skills-manifest.json     Version manifest for all skills (validated against SKILL.md frontmatter and VERSION)
  core/                    Rules (with Brain path), Brain templates (About me, Passwords, when-stuck), checkpoint engine
  adapters/                Per-client metadata and hook bridges
  tests/                   Unit tests (install, rollback, uninstall, checkpoint, TUI, setup)
  demo/                    Original v0.1.0 launch reel assets (historical, under the old name)
  docs/                    Architecture, compatibility, quickstart, fresh-Windows test plan, evidence, privacy, troubleshooting
```

### Tests and checks

```bash
python -m unittest discover -s tests -v
python scripts/validate_skills.py
python scripts/sanitize_report.py --repo . --strict
python scripts/install_core.py --dry-run --profile-root ./tmp-profile --clients codex,claude,freebuff --brain markdown
bash -n bootstrap.sh
bash -n ubuntu.sh
```

For a manual end-to-end check on a clean Windows VM or fresh profile (UAC, winget installs, every menu screen, sign-in, Win+H, first-message memory), follow the [Fresh Windows Test Plan](docs/fresh-windows-test-plan.md).

Measured evidence and limitations from the earlier release live in [docs/evidence.md](docs/evidence.md).

### Upgrading from Agent Stack

Yap is the new name of the project previously published as **Agent Stack** (`arbhlabs/agent-stack`).
Re-running the one-line command cleans the old rule block and writes the new one. `yap uninstall` also reads old manifests and restores the original files. Your old `AgentStackBrain` or `AgentStackVault` folder is left untouched; copy any notes you want into the new `YapBrain` / `YapVault` folder.

## More docs

- [Quick Start](docs/quickstart.md) · [Architecture](docs/architecture.md) · [Compatibility](docs/compatibility.md)
- [Freebuff Setup](docs/freebuff.md) · [Fresh Windows Test Plan](docs/fresh-windows-test-plan.md) · [Evidence & Limitations](docs/evidence.md) · [Troubleshooting](docs/troubleshooting.md) · [Privacy](docs/privacy.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

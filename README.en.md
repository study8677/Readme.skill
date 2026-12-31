<div align="center">

# Readme.skill

### How many days did you start an AI coding session this year?

Make a year-in-review poster with monthly activity, or ask Claude Code or Codex for a deeper developer profile.

[![Stars](https://img.shields.io/github/stars/study8677/Readme.skill?style=flat-square&logo=github&color=yellow)](https://github.com/study8677/Readme.skill/stargazers)
[![Forks](https://img.shields.io/github/forks/study8677/Readme.skill?style=flat-square&logo=github&color=blue)](https://github.com/study8677/Readme.skill/network/members)
[![Issues](https://img.shields.io/github/issues/study8677/Readme.skill?style=flat-square&logo=github)](https://github.com/study8677/Readme.skill/issues)
[![License](https://img.shields.io/github/license/study8677/Readme.skill?style=flat-square&color=green)](./LICENSE)
[![Version](https://img.shields.io/badge/main-v2.6.0-purple?style=flat-square)](./.claude-plugin/plugin.json)
[![Featured](https://img.shields.io/badge/Featured-Ruan%20Yifeng%20Weekly%20%23395-red?style=flat-square)](https://www.ruanyifeng.com/blog/2026/05/weekly-issue-395.html)
[![Linux Do](https://img.shields.io/badge/Community-Linux%20Do-orange?style=flat-square)](https://linux.do/)

🌐 [中文版](./README.md) · **English**　|　[📥 Install](#-install-in-30-seconds) · [🎬 What it looks like](#-what-the-output-looks-like) · [❓ FAQ](#-faq) · [🗺️ Roadmap](#-roadmap)

</div>

---

## Preview a year in review without sharing personal records

<p align="center">
  <a href="./examples/yearly/demo_year_20261212_en.md">
    <img src="./examples/yearly/demo_year_20261212_en.png" width="385" alt="Synthetic recap with 192 active days, 546 session starts and a peak of 26 days in October"/>
  </a>
</p>

<p align="center">
  <a href="./examples/yearly/demo_year_20261212_en.png">Full poster</a> ·
  <a href="./examples/yearly/demo_year_20261212_en.md">Check each month</a> ·
  <a href="./examples/yearly/README.en.md">Make your own</a> ·
  <a href="./examples/profile_20260528_en.md">Earlier full profile</a>
</p>

This **synthetic example** omits December commit data, so the poster reports 11 months of commit coverage. Reproduce the Chinese and English Markdown and SVG files with Python 3.9+ from this repository. No plugin, login or session data required.

```sh
python3 skills/readme-skill/scripts/year_report.py --demo
```

For your own annual report, [supply monthly totals](examples/yearly/README.en.md) or point the tool at a closed Codex database to count thread creation times only. The annual renderer runs offline. Check the date range and coverage before sharing.

**Upgrading**　The latest release is [v2.6.0](https://github.com/study8677/Readme.skill/releases/tag/v2.6.0) ([plugin manifest](.claude-plugin/plugin.json) `2.6.0`). For older versions or a standalone `SKILL.md`, install the entire skill folder using the steps below. [Changes](CHANGELOG.md) · [Make your annual recap](examples/yearly/README.en.md) · [Show your profile](https://github.com/study8677/Readme.skill/discussions)

---

## ✨ What you get

- **A long-form report** ([sample](./examples/profile_20260515_en.md)) — 10 dimensions, narrative-driven: AI-native practice / Cache leverage / Session architecture / Token economics / Evolution curve / Project domains …
- **Monthly / time-window reports** — scope the analysis to `2026-05`, `2026-03 to 2026-05`, or `last 30 days` to see what changed during a specific AI-coding stage.
- **A vertical poster** ([sample SVG](./examples/poster_20260515_en.svg)) — 1080×1920, six hero numbers + AI-written verdict line + identity badges + one-line install CTA. Post it to X / LinkedIn / Mastodon as-is.
- **Offline annual renderer**. The full profile can query GitHub via `gh`. Your assistant’s own data settings apply.
- **Redacted by default**: project names become "Project A/B/C", private repos become `Private Repo X`, API keys / tokens / emails scrubbed via OWASP-style regex.
- **One-line preview**: say "show a synthetic demo" after installing to preview the annual card without touching personal files, or say "build my AI usage profile" for the full report.

## 🎯 Who this is for

| You are | What you'd use it for |
| --- | --- |
| **A developer job-hunting** | Pin a real picture of how you collaborate with AI on top of your GitHub profile — **stronger than "proficient with AI tools" on any resume** |
| **An AI-native practitioner** | Quantify your cache leverage, multi-model orchestration, self-built skill count — things you can't easily prove in an interview |
| **Doing year-end / monthly / weekly reviews** | One run gets you a full-history or selected-month heatmap + Evolution curve + working rhythm. Recap material, done. |
| **A creator on X / LinkedIn / Substack** | The poster ships three built-in viral pieces (verdict + badges + install CTA). Sharing loop closes itself. |
| **A team tech lead** | Have your team each run one — discover AI best practices, not just best workers. |

## ⚡ Install in 30 seconds

### Option 0: Claude Code Plugin (recommended — two lines)

Inside Claude Code:

```
/plugin marketplace add study8677/Readme.skill
/plugin install readme-skill@study8677
```

Claude Code auto-discovers `skills/readme-skill/SKILL.md` and mounts it. No manual symlinking.

### Install the full skill folder

For a first install, clone the repository and choose the path for your assistant. Check for customizations before updating an existing installation. The links use the files in your clone, including future updates.

```sh
git clone https://github.com/study8677/Readme.skill.git
cd Readme.skill

# Claude Code
mkdir -p ~/.claude/skills
test -e ~/.claude/skills/readme-skill || ln -s "$PWD/skills/readme-skill" ~/.claude/skills/readme-skill

# Codex
mkdir -p ~/.codex/skills
test -e ~/.codex/skills/readme-skill || ln -s "$PWD/skills/readme-skill" ~/.codex/skills/readme-skill
```

To upgrade a single-file install, copy the bundled `scripts/` beside your existing skill file and update `SKILL.md`. The standalone demo can also run directly from the clone.

### Option 2: Install from the Release archive (no git clone)

**First install**: download and extract the release archive, then copy the full skill folder with the no-overwrite guard. If `~/.claude/skills/readme-skill` already exists, this command leaves the existing installation untouched (for Codex, use `~/.codex/skills/readme-skill`).

```sh
curl -fsSL https://github.com/study8677/Readme.skill/archive/refs/tags/v2.6.0.tar.gz -o Readme.skill-2.6.0.tar.gz
tar -xzf Readme.skill-2.6.0.tar.gz
mkdir -p ~/.claude/skills
test -e ~/.claude/skills/readme-skill || cp -R Readme.skill-2.6.0/skills/readme-skill ~/.claude/skills/readme-skill
```

**Upgrading an existing copy**

If `~/.claude/skills/readme-skill` is a symlink to a local git clone, update that clone (for example with `git pull`) instead of replacing the link with a copied folder. The commands stage and verify `SKILL.md`, `scripts/year_report.py` and `scripts/year_demo.json` before moving your current copy to a backup outside `~/.claude/skills/`. For Codex, replace `.claude` with `.codex` below.

```sh
release_dir="Readme.skill-2.6.0/skills/readme-skill"
target="$HOME/.claude/skills/readme-skill"
backup="$HOME/.claude/readme-skill-backup-$(date +%Y%m%d%H%M%S)"

if [ -L "$target" ]; then
  echo "Symlink detected at $target; update your git clone instead."
elif [ -d "$target" ]; then
  test ! -e "$backup" && test ! -L "$backup" &&
  test -f "$release_dir/SKILL.md" &&
  test -f "$release_dir/scripts/year_report.py" &&
  test -f "$release_dir/scripts/year_demo.json" &&
  stage=$(mktemp -d "$HOME/.claude/readme-skill-stage.XXXXXXXX") &&
  cp -R "$release_dir" "$stage/new" &&
  cmp -s "$release_dir/SKILL.md" "$stage/new/SKILL.md" &&
  cmp -s "$release_dir/scripts/year_report.py" "$stage/new/scripts/year_report.py" &&
  cmp -s "$release_dir/scripts/year_demo.json" "$stage/new/scripts/year_demo.json" &&
  mv "$target" "$backup" &&
  if mv "$stage/new" "$target"; then
    rmdir "$stage"
    echo "Upgraded. Previous copy saved at $backup"
  else
    if [ ! -e "$target" ] && [ ! -L "$target" ]; then mv "$backup" "$target"; fi
    echo "Upgrade failed. Check $target and $backup." >&2
    false
  fi
fi
```

Any local edits or extra files remain in `"$backup"` so you can copy them back after upgrading. To roll back in the same shell, verify `"$backup"` exists first and move `"$target"` aside instead of deleting it.

```sh
rollback_aside="$HOME/.claude/readme-skill-rollback-$(date +%Y%m%d%H%M%S)"
test ! -L "$backup" &&
test -d "$backup" &&
test -f "$backup/SKILL.md" &&
{
  test -f "$backup/scripts/year_report.py" ||
  { test ! -L "$backup/SKILL.md" &&
    python3 -c '
import hashlib, sys
from pathlib import Path

digest = hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
sys.exit(digest != "25ecded90f7fbfffa82648416bdad288bcb6c4f1300ed2660909c5eec4ae01da")
' "$backup/SKILL.md"; }
} &&
test ! -e "$rollback_aside" && test ! -L "$rollback_aside" &&
test ! -L "$target" &&
{ test ! -e "$target" || mv "$target" "$rollback_aside"; } &&
if mv "$backup" "$target"; then
  echo "Restored $target from $backup"
else
  if [ -d "$rollback_aside" ] && [ ! -e "$target" ] && [ ! -L "$target" ]; then
    mv "$rollback_aside" "$target"
  fi
  echo "Rollback failed. Check $target and $backup." >&2
  false
fi
```

The v2.5.1 skill directory contained only `SKILL.md`. The command uses Python 3 to verify an exact copy of that release file before allowing a rollback without the annual renderer. If `"$backup"` is missing, is a symlink, or does not contain the expected skill files, the command stops without modifying `"$target"`. Delete the backup and rollback directories once you no longer need them.

## 🎬 Use it

**Annual recap**　Say “Show a synthetic demo” or “Build my AI coding year in review using output/months.json.”

**Full profiles and monthly reports**　These requests use broader data sources.

- "build my AI usage profile"
- "summarize my Claude / Codex history"
- "make me an AI-native README"
- "generate my AI profile" / "生成我的 AI 档案"
- "build my AI usage profile for May 2026"
- "analyze my AI coding changes from 2026-03 to 2026-05"
- "analyze my Claude usage"

The AI runs the full pipeline and writes both the Markdown profile and a validated SVG poster: `output/profile_<date>_en.md` + `output/poster_<date>_en.svg` for English requests, or `output/profile_<date>.md` + `output/poster_<date>_zh.svg` for Chinese/default. Unless you explicitly say "no poster" or "markdown only", the poster is generated by default. If you specify a month or date range, filenames include the window, e.g. `output/profile_202605_<date>_en.md` and `output/poster_202605_<date>_<lang>.svg`.

### Shareable vs private mode

- **Default (shareable)** — project names → "Project A/B/C", private repos → "Private Repo X".
- **Private** — say "private version / show real names / 私人版", real names kept (still scrubs API keys / emails).

## 🌐 Supported AI coding tools

| Tool | Status | Data source |
| --- | --- | --- |
| **Claude Code** | ✅ Full support | `~/.claude/stats-cache.json` + `history.jsonl` + `projects/*/*.jsonl` + plans + skills + settings |
| **Codex CLI** | ✅ Full support | `~/.codex/state_5.sqlite` (read-only) + `history.jsonl` + skills + automations + rules |
| **Kiro (AWS)** | ✅ v2.5 added | `~/.kiro/sessions/cli/*.{json,jsonl}` + `~/.local/share/kiro-cli/data.sqlite3` + `~/.kiro/{agents,skills,steering,prompts,settings}` |
| **Trae (ByteDance)** | ⚠️ v2.5 partial | `~/Library/Application Support/Trae/User/{workspaceStorage,globalStorage}/state.vscdb` (chat metadata, read-only) + workspace `.trae/{rules,skills}`. **Token usage is held by cloud API; this skill stays offline, so token numbers will be missing by default.** |
| **Gemini Antigravity (Google)** | ✅ v2.5 added (community PR [#1](https://github.com/study8677/Readme.skill/pull/1)) | `~/.gemini/antigravity/brain/<uuid>/`: per-task `*.metadata.json` + `task.md` / `implementation_plan.md` / `walkthrough.md`. **Tokens unavailable** — task/artifact counts + text-scale estimate (non-billing) only. |
| **Cursor (Anysphere)** | ✅ v2.5.3 enhanced | `~/Library/Application Support/Cursor/User/{workspaceStorage,globalStorage}/state.vscdb` `composer.composerHeaders` metadata (title / subtitle / workspace / timestamps / changed lines) + `composer.*` / `aiService.*` keys + workspace `.cursor/{rules,mcp.json}` / `.cursorrules`. **Authoritative tokens are in cloud dashboard**, not mixed into local totals. |
| **GitHub** | ✅ Public contributions | `gh api graphql` — default 365-day window; selected month/date-range reports use that same window for contributions / top repos; languages and stars are current repo properties |
| **Local git** | ✅ Full support | Read-only `git log` in each project, default past year; selected month/date-range reports use that same window for commits / +- lines |

> Using a different AI IDE? Open an issue with the local data paths — I'll wire it in the same pattern.

## 📊 What the output looks like

Two artifacts:

### 1. Markdown profile — long-form report

10 dimensions of narrative. See the full sample: [examples/profile_20260515_en.md](./examples/profile_20260515_en.md)

<details>
<summary>Expand the 10-dimension structure</summary>

- Personal philosophy (from GitHub bio)
- Overview (key numbers + velocity metrics)
- Stage change analysis (for selected months / date ranges, compared with the previous equal-length period or the first vs second half of the window)
- 🚀 Velocity & Leverage — how much faster / wider AI made you
- 🤖 AI-Native practice (multi-model orchestration, power features, prompt caching, reasoning effort)
- 🔧 AI infrastructure — what tooling you built for AI
- 🛠️ AI collaboration style (slash commands + session architecture)
- 📂 Projects & domains (anonymized table + dual-tool orchestration mode)
- 🧬 Evolution curve — the growth arc of your AI usage
- 💡 Topics & keywords
- ⏱️ Working rhythm (24h heatmap, longest streak, peak day)
- 💎 Token economics (cache leverage / model migration / monthly trend)
- 💰 Output × input (GitHub-first; token tables demoted to reference)

</details>

### 2. SVG poster — one image, infinitely shareable

1080×1920 vertical. The **v2.4 viral edition** bakes in three pieces:

- **A. AI verdict quote** (two-line big headline written from real data — e.g. converts your token volume to "equivalent to N copies of *War & Peace*")
- **B. Identity badges** (top 4 capsules: TWO-ENGINE / CACHE MASTER / SKILL BUILDER / POLYGLOT / TOKEN WHALE — auto-detected)
- **C. 30-second install CTA** (bottom: install commands + repo URL, so anyone seeing it can generate their own)
- 6 hero numbers + Evolution timeline + Cache leverage rank + Top slash commands
- Auto-picks zh / en from the language you asked in: [中文版](./examples/example_poster_zh.svg) · [English](./examples/example_poster_en.svg)
- Validates the SVG as standalone XML after generation, preventing raw `&` / `<` dynamic text from breaking browser preview

#### Convert poster to PNG (for social posting)

```bash
# Pick one SVG. Annual demo (bundled):
svg="examples/yearly/demo_year_20261212_en.svg"
# Or a full-profile poster; use your own file's date and language:
# svg="output/poster_20260528_en.svg"

# Option 1: rsvg-convert (brew install librsvg)
rsvg-convert -h 1920 "$svg" > poster.png

# Option 2: open in browser, screenshot
open "$svg"

# Option 3: chromium headless
chromium --headless --screenshot=poster.png --window-size=1080,1920 "$svg"
```

## 🆚 How this is different

| Project | Data source | Output | Privacy | Focus |
| --- | --- | --- | --- | --- |
| **Readme.skill** | Local Claude/Codex chats + GitHub + git log | Long report + poster | Source controls / default redaction | **AI collaboration depth** |
| WakaTime | IDE plugin, live upload | Web dashboard | Uploaded | Coding hours |
| github-readme-stats | GitHub API | Profile card | Public only | Contribution count |
| GitHub Skyline | GitHub contribution calendar | 3D model | Public only | Visual flex |

In short: **other tools measure "how much code you wrote", Readme.skill measures "how you write code with AI."**

## 🛡️ Privacy commitment

- The annual renderer uses only the selected counts or Codex timestamps. The full profile inspects local sources and can query GitHub through `gh`. An AI assistant may send tool results to its model provider.
- Conversation bodies (`message.content`) are read for keyword / collaboration-style / session-architecture signal — **raw text never enters the report**.
- Default mode anonymizes project paths and private-repo names. OWASP-style regex scrubs API keys / tokens / webhooks / emails.
- The skill never modifies anything under `~/.claude` or `~/.codex` (SQLite opened with `mode=ro&immutable=1` — physically read-only).
- Reports land in the current dir's `./output/`. You can `rm` or grep them any time.

## 🗺️ Roadmap

- **Monthly reports on main** — ✅ Monthly / time-window reports ([#3](https://github.com/study8677/Readme.skill/issues/3)): supports `2026-05`, explicit date ranges, and last-N-days windows with unified filtering across all filterable sources.
- **v2.5 series** — ✅ Kiro (AWS) / Trae (ByteDance) / Antigravity support ([#2](https://github.com/study8677/Readme.skill/issues/2)); Cursor followed in v2.5.1, so 6 AI coding tools are now covered. Weekly Recap mode and Community Gallery still rolling out
- **Planned** — `--diff` mode for comparing against the last generated report snapshot; milestone badges (BILLION CLUB / 10K STARS)
- **v3.0** — Self-learning skill: tunes narrative tone from user feedback

Want one of these sooner? [Vote in Issues](https://github.com/study8677/Readme.skill/issues) or [open a Discussion](https://github.com/study8677/Readme.skill/discussions).

## 🤝 Want to contribute?

- **Got an interesting profile** → screenshot it in [Discussions › Show your profile](https://github.com/study8677/Readme.skill/discussions). Top ones go into the homepage gallery.
- **Add support for another AI IDE** → open an issue with the local data paths, then PR following [SKILL.md Step 2/3](./skills/readme-skill/SKILL.md).
- **Improve the verdict / badge logic** → just edit Tone A-F or badge triggers in [SKILL.md Step 8b](./skills/readme-skill/SKILL.md).
- **Translate the README** → currently zh/en. JP / KR / PT / ES PRs welcome.

## ❓ FAQ

<details>
<summary><b>Will it upload my chats anywhere?</b></summary>

The standalone annual renderer works offline and skips message content. A full profile may analyze messages through your AI assistant, whose processing and retention settings apply. Use `--demo` to preview without personal data.

</details>

<details>
<summary><b>I've never used Codex. Will it still work?</b></summary>

Yes. The skill has built-in graceful degradation: no `~/.codex/state_5.sqlite` → Codex section is skipped, report generates from Claude data only.

</details>

<details>
<summary><b>I don't want my project names visible to others</b></summary>

Default is anonymized. Projects become "Project A/B/C", private repos become `Private Repo X`. Want real names? Just say "private version".

</details>

<details>
<summary><b>Can I run it from ChatGPT / Cursor instead of Claude Code?</b></summary>

In theory — SKILL.md is a markdown instruction set; **any agent that can call file-reading and shell tools can run it**. Currently tested only on Claude Code + Codex CLI. PR'd results from other agents welcome.

</details>

<details>
<summary><b>How long does it take?</b></summary>

Usually 2–5 minutes. Most of it is `gh api graphql` (GitHub) + jq aggregation over many JSONL files. The poster adds 20–40 seconds.

</details>

<details>
<summary><b>What does the annual script do?</b></summary>

The annual renderer creates a reproducible monthly table and poster. The full profile uses your assistant to interpret working patterns from authorized sources. See the [skill guide](./skills/readme-skill/SKILL.md).

</details>

## 💌 Acknowledgments & friends

- 🎉 2026-05-08: featured in [Ruan Yifeng's *Weekly for Tech Lovers* #395](https://www.ruanyifeng.com/blog/2026/05/weekly-issue-395.html) under "AI Related" — one of the most widely-read independent tech newsletters in the Chinese developer community.
- 🐧 Huge feedback + early adopters from [Linux Do](https://linux.do/).
- 💜 Thanks to the Claude Code team and Codex CLI team — they made "AI describing itself" possible.

## ⭐ Star history

[![Stargazers over time](https://api.star-history.com/svg?repos=study8677/Readme.skill&type=Date)](https://star-history.com/#study8677/Readme.skill&Date)

## 📜 License

[MIT](./LICENSE) — use it however you like, just rename to your own repo.

---

<div align="center">

**Find it useful? A ⭐ goes a long way.**

[⬆ Back to top](#readmeskill) · [📥 Install](#-install-in-30-seconds) · [💬 Open Issue](https://github.com/study8677/Readme.skill/issues) · [💡 Start Discussion](https://github.com/study8677/Readme.skill/discussions)

</div>

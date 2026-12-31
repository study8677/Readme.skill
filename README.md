<div align="center">

# Readme.skill

### 这一年，有多少天你和 AI 一起写代码？

用年度海报展示新会话、活跃天数和逐月变化。也可以让 Claude Code 或 Codex 生成更详细的开发者画像。

[![Stars](https://img.shields.io/github/stars/study8677/Readme.skill?style=flat-square&logo=github&color=yellow)](https://github.com/study8677/Readme.skill/stargazers)
[![Forks](https://img.shields.io/github/forks/study8677/Readme.skill?style=flat-square&logo=github&color=blue)](https://github.com/study8677/Readme.skill/network/members)
[![Issues](https://img.shields.io/github/issues/study8677/Readme.skill?style=flat-square&logo=github)](https://github.com/study8677/Readme.skill/issues)
[![License](https://img.shields.io/github/license/study8677/Readme.skill?style=flat-square&color=green)](./LICENSE)
[![Version](https://img.shields.io/badge/main-v2.6.0-purple?style=flat-square)](./.claude-plugin/plugin.json)
[![Featured](https://img.shields.io/badge/Featured-阮一峰周刊%20%23395-red?style=flat-square)](https://www.ruanyifeng.com/blog/2026/05/weekly-issue-395.html)
[![Linux Do](https://img.shields.io/badge/Community-Linux%20Do-orange?style=flat-square)](https://linux.do/)

🌐 **中文** · [English](./README.en.md)　|　[📥 安装](#-30-秒装上) · [🎬 看效果](#-它长什么样) · [❓ FAQ](#-faq) · [🗺️ Roadmap](#-roadmap)

</div>

---

## 先看年报，无需提供任何个人记录

<p align="center">
  <a href="./examples/yearly/demo_year_20261212_zh.md">
    <img src="./examples/yearly/demo_year_20261212_zh.png" width="385" alt="模拟年度回顾，192 个活跃日，546 次新会话，10 月有 26 个活跃日"/>
  </a>
</p>

<p align="center">
  <a href="./examples/yearly/demo_year_20261212_zh.png">查看大图</a> ·
  <a href="./examples/yearly/demo_year_20261212_zh.md">核对逐月数字</a> ·
  <a href="./examples/yearly/README.md">生成我的年报</a> ·
  <a href="./examples/profile_20260528.md">查看旧版完整画像</a>
</p>

这是一份**虚构样例**。12 月没有可用的提交数据，海报就把提交覆盖范围标为 11 个月。你可以在本仓库根目录用 Python 3.9+ 重现它，生成中英文 Markdown 和 SVG。无需安装插件、登录账号或提供会话。

```sh
python3 skills/readme-skill/scripts/year_report.py --demo
```

生成自己的年报有两条路。可以[提供月度数字](examples/yearly/README.md)，也可以显式指定已关闭的 Codex 数据库，仅按会话创建时间统计。年报工具不联网。分享前请复核时间范围和缺失月份。

**升级提示**　最新版本为 [v2.6.0](https://github.com/study8677/Readme.skill/releases/tag/v2.6.0)（[插件清单](.claude-plugin/plugin.json) `2.6.0`）。使用旧版或只装了 `SKILL.md` 时，请按下方步骤安装整个技能目录。[变更记录](CHANGELOG.md) · [生成我的年报](examples/yearly/README.md) · [Show your profile](https://github.com/study8677/Readme.skill/discussions)

---

## ✨ 它能给你什么

- **一份长报告**（[示例](./examples/profile_20260515.md)）— 10 个维度叙事：AI-native 实践 / Cache leverage / Session 架构 / Token 经济学 / Evolution 曲线 / 项目领域 …
- **月度 / 阶段报告** — 可以指定 `2026-05`、`2026-03 到 2026-05`、`最近30天`，看某个阶段 AI 编码带来的效果和变化。
- **一张竖屏海报**（[示例 SVG](./examples/poster_20260515_zh.svg)）— 1080×1920，6 个英雄数字 + AI 自评金句 + 身份徽章 + 一键安装 CTA，社媒直发不丢人。
- **年报可离线生成**。完整画像可通过 `gh` 查询 GitHub，助手处理数据的方式取决于所用服务。
- **默认匿名**：项目名变 「项目 A/B/C」，私有仓变 `Private Repo X`，API key / token / 邮箱按 OWASP 正则清洗。
- **一句话预览**　安装后说「预览虚构年报」，不会触发完整画像的数据采集。

## 🎯 谁会想用

| 你是 | 你能用它做什么 |
| --- | --- |
| **正在求职的开发者** | 在 GitHub profile 顶部放一张你跟 AI 协作的真实画像，**比简历的 "熟练使用 AI 工具" 强 100 倍** |
| **AI-Native 实践派** | 量化展示你的 cache leverage、多模型编排、自建 skill 数 —— 这些数字用面试讲不出来 |
| **年终复盘 / 月报 / 周报困难户** | 跑一次，得到全量或指定月份的活跃热力图 + Evolution 曲线，复盘材料一键齐 |
| **小红书 / 推特 / 微信 创作者** | 海报内置传播 3 件套（金句 + 徽章 + 安装 CTA），转发链路天然形成 |
| **团队 Tech Lead** | 让团队每人跑一份，了解大家的 AI 协作深度，找 best practice 而不是 best worker |

## ⚡ 30 秒装上

### 方式零：Claude Code Plugin（推荐 —— 两行命令）

在 Claude Code 里：

```
/plugin marketplace add study8677/Readme.skill
/plugin install readme-skill@study8677
```

Claude Code 自动发现 `skills/readme-skill/SKILL.md` 并挂载，无需手动 symlink。

### 安装完整技能目录

首次安装先克隆仓库。下面两条安装路径任选其一。若已安装，请先检查已有目录，保留自行修改的文件。软链接指向本地克隆，更新该克隆后即可使用新版本。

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

已安装单文件版时，可将仓库的 `skills/readme-skill/scripts/` 复制到原有 `SKILL.md` 旁，并更新 `SKILL.md`。只体验年报时，直接在克隆目录运行上面的演示命令即可。

### 方式二：从 Release 归档包安装（不克隆 git 历史）

**首次安装**：先下载并解压归档包，再使用带防覆盖保护的命令复制完整目录。如果 `~/.claude/skills/readme-skill` 已存在，该命令不会覆盖旧目录，而是保持原样（Codex 请改用 `~/.codex/skills/readme-skill`）。

```sh
curl -fsSL https://github.com/study8677/Readme.skill/archive/refs/tags/v2.6.0.tar.gz -o Readme.skill-2.6.0.tar.gz
tar -xzf Readme.skill-2.6.0.tar.gz
mkdir -p ~/.claude/skills
test -e ~/.claude/skills/readme-skill || cp -R Readme.skill-2.6.0/skills/readme-skill ~/.claude/skills/readme-skill
```

**升级已有的复制目录（可回退）**

如果 `~/.claude/skills/readme-skill` 是指向本地 git 克隆的软链接，请直接在该克隆仓库里更新（例如 `git pull`），不要把软链接替换成复制目录。以下命令先复制并核对归档包里的 `SKILL.md`、`scripts/year_report.py` 与 `scripts/year_demo.json`，再将旧目录移到 `~/.claude/skills/` 之外备份并安装新版。Codex 请将下方路径中的 `.claude` 改为 `.codex`。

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

本地修改或额外文件都会保留在 `"$backup"` 中，确认新版可用后再按需拷回。如需在同一终端回退到旧版本，请先确认 `"$backup"` 存在，并将 `"$target"` 移到一旁而非直接删除。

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

v2.5.1 版的技能目录只有 `SKILL.md`。如果备份中没有年报脚本，命令会用 Python 3 校验该文件与 v2.5.1 发布版完全一致，再允许回退。如果 `"$backup"` 不存在、是软链接或缺少预期的技能文件，命令会直接中止且保持 `"$target"` 原样；确认无需保留后再删除备份和回退移出的目录。

## 🎬 怎么用

**年报**　说「预览虚构年报」或「用我提供的 output/months.json 生成 AI 编程年报」。

**完整画像或月报**　以下请求会用到更广的数据源。

- 「生成我的 AI 档案」
- 「做一份 AI-native README」
- 「分析我的 Claude / Codex 使用情况」
- 「生成 2026-05 的 AI 月度报告」
- 「分析 2026-03 到 2026-05 AI 编码变化」
- "build my AI usage profile"
- "build my AI usage profile for May 2026"
- "summarize my Claude / Codex history"

AI 会跑完整套流程，把结果写到 `output/profile_<日期>.md` + `output/poster_<日期>_<lang>.svg`，并在结束前校验 SVG 能被浏览器正常解析。除非你明确说「不要海报 / 只要 markdown」，否则默认会生成海报。如果指定月份 / 时间范围，文件名会带上窗口后缀，例如 `output/profile_202605_<日期>.md` 和 `output/poster_202605_<日期>_<lang>.svg`。中文提问出中文版，英文提问出英文版。

### 私人版 vs 分享版

- **默认（分享版）** — 项目名匿名为「项目 A/B/C」，私有仓库改为「Private Repo X」。
- **私人版** — 加一句「私人版 / 不要脱敏 / show real names」，AI 会保留真实名字（仍会脱敏 API key、邮箱）。

## 🌐 支持的 AI 编程工具

| 工具 | 状态 | 数据源 |
| --- | --- | --- |
| **Claude Code** | ✅ 完整支持 | `~/.claude/stats-cache.json` + `history.jsonl` + `projects/*/*.jsonl` + plans + skills + settings |
| **Codex CLI** | ✅ 完整支持 | `~/.codex/state_5.sqlite` (read-only) + `history.jsonl` + skills + automations + rules |
| **Kiro (AWS)** | ✅ v2.5 新增 | `~/.kiro/sessions/cli/*.{json,jsonl}` + `~/.local/share/kiro-cli/data.sqlite3` + `~/.kiro/{agents,skills,steering,prompts,settings}` |
| **Trae (ByteDance)** | ⚠️ v2.5 部分支持 | `~/Library/Application Support/Trae/User/{workspaceStorage,globalStorage}/state.vscdb`（chat 元数据，read-only）+ 项目 `.trae/{rules,skills}`。**token 用量走云端 API，本 skill 不联网，默认缺失** |
| **Gemini Antigravity (Google)** | ✅ v2.5 新增（社区 PR [#1](https://github.com/study8677/Readme.skill/pull/1) 贡献） | `~/.gemini/antigravity/brain/<uuid>/`：每个 task/session 的 `*.metadata.json` + `task.md` / `implementation_plan.md` / `walkthrough.md`。**token 不可得**，按 task/artifact 计数 + text-scale 估算（非计费） |
| **Cursor (Anysphere)** | ✅ v2.5.3 增强 | `~/Library/Application Support/Cursor/User/{workspaceStorage,globalStorage}/state.vscdb` 的 `composer.composerHeaders`（标题 / subtitle / workspace / 时间 / 变更行数元数据）+ `composer.*` / `aiService.*` keys + 项目 `.cursor/{rules,mcp.json}` / `.cursorrules`。**token 权威在云端 dashboard**，本地不混算 |
| **GitHub** | ✅ 公开贡献 | `gh api graphql` —— 默认 365 天；指定时间范围时按窗口统计 contributions / top repos，语言和 stars 作为当前仓库属性展示 |
| **本地 Git** | ✅ 完整支持 | 项目内只读 `git log`，默认过去一年；指定时间范围时按窗口统计 commit / +- 行数 |

> 用别的 AI IDE？欢迎提 Issue 告诉我数据路径，我会按同样模式接入。

## 📊 它长什么样

两份产物：

### 1. Markdown profile —— 长报告

10 个维度叙事，参考完整示例：[examples/profile_20260515.md](./examples/profile_20260515.md)

<details>
<summary>展开看 10 个维度结构</summary>

- 个人理念（来自 GitHub bio）
- 一览（关键数字 + velocity 指标）
- 阶段变化（指定月份 / 时间范围时，对比上一等长周期或窗口内前后半段）
- 🚀 Velocity & Leverage — AI 让你快了多少、广了多少
- 🤖 AI-Native 实践（多模型编排、高级能力、prompt caching、reasoning effort）
- 🔧 AI 基础设施 — 你造了什么工具给 AI 用
- 🛠️ AI 协作风格（slash 命令 + Session 架构）
- 📂 项目与领域分布（脱敏表 + 双工具编排模式）
- 🧬 Evolution 曲线 — AI 用法的成长弧线
- 💡 兴趣主题 & 关键词
- ⏱️ 工作节奏（24h 热力、连续活跃、峰值日）
- 💎 Token 经济学（cache leverage / 模型迁移 / 月度趋势）
- 💰 产出 & 投入（GitHub 优先，token 表降级到参考）

</details>

### 2. SVG 海报 —— 一张图传播

1080×1920 竖屏，**v2.4 链式传播版**自带 3 件套：

- **A. AI 自评金句**（双行大字，根据数据画像写出有人格的评价 —— 把 token 量换算成「等于 N 万遍《红楼梦》」）
- **B. 身份徽章**（顶部 4 胶囊：TWO-ENGINE / CACHE MASTER / SKILL BUILDER / POLYGLOT / TOKEN WHALE 等，自动判定）
- **C. 30 秒安装 CTA**（底部 install 命令 + 仓库 URL，让看到的人能立刻生成自己的）
- 6 个英雄数字 + Evolution 时间线 + Cache leverage 排行 + Top slash 命令
- 自动按提问语言选中/英：[中文版](./examples/example_poster_zh.svg) · [English](./examples/example_poster_en.svg)
- 生成后会做 SVG XML 解析校验，避免裸 `&` / `<` 等动态文本导致浏览器打开时报错

#### 海报转 PNG（用于发社媒）

```bash
# 先选定一个 SVG。年度回顾演示（仓库自带）：
svg="examples/yearly/demo_year_20261212_zh.svg"
# 或完整画像的海报（换成你自己文件的日期和语言）：
# svg="output/poster_20260528_zh.svg"

# 方式 1: rsvg-convert （需要 brew install librsvg）
rsvg-convert -h 1920 "$svg" > poster.png

# 方式 2: 用 Chrome / 浏览器
open "$svg"     # macOS 默认打开 → 右键另存为 PNG / 截图

# 方式 3: chromium headless
chromium --headless --screenshot=poster.png --window-size=1080,1920 "$svg"
```

## 🆚 跟同类项目有啥不同

| 项目 | 数据来源 | 输出 | 隐私 | 重点 |
| --- | --- | --- | --- | --- |
| **Readme.skill** | 本地 Claude/Codex 对话 + GitHub + git log | 长报告 + 海报 | 按模式选择来源 / 默认脱敏 | **AI 协作深度** |
| WakaTime | IDE 插件实时上报 | 网页 dashboard | 上传服务器 | 编程时长 |
| github-readme-stats | GitHub API | profile 卡片 | 公开数据 | 贡献量 |
| GitHub Skyline | GitHub 贡献日历 | 3D 模型 | 公开数据 | 视觉炫 |

简单说：**别的工具看你"写了多少代码"，Readme.skill 看你"怎么和 AI 一起写代码"**。

## 🛡️ 隐私承诺

- 年报渲染器只读取指定的汇总文件或 Codex 时间列。完整画像会检查本机资料，并可通过 `gh` 查询 GitHub。如果由 AI 代理操作，助手使用的模型服务还可能处理工具输出。
- 对话正文（`message.content`）可被读取以增强关键词、协作风格、Session 架构分析，**但原文不会写进报告**
- 默认对项目名、私有仓库做匿名映射；按 OWASP-style 正则清洗 API key / token / webhook / 邮箱
- skill 不会修改 `~/.claude` 或 `~/.codex` 下任何文件（SQLite 用 `mode=ro&immutable=1` 打开）
- 报告生成后写到当前目录的 `./output/`，**你随时可以 `rm` 或全文搜查**

## 🗺️ Roadmap

- **月报（已合入 main）** — ✅ 月度 / 时间范围报告（[#3](https://github.com/study8677/Readme.skill/issues/3)）：支持 `2026-05`、日期区间、最近 N 天，所有可过滤数据按统一窗口统计。
- **v2.5 系列** — ✅ Kiro (AWS) / Trae (ByteDance) / Antigravity 适配（[#2](https://github.com/study8677/Readme.skill/issues/2)），后续 v2.5.1 加入 Cursor，现已支持 6 个 AI 编程工具；Weekly Recap 模式与首页 Community Gallery 持续迭代
- **后续计划** — `--diff` 跟上次生成的报告做快照对比；里程碑徽章（BILLION CLUB / 10K STARS）
- **v3.0** — 让 skill 自己学：根据用户反馈调整叙事 tone

想看哪个先做？[去 Issue 投票](https://github.com/study8677/Readme.skill/issues) 或者 [开 Discussion](https://github.com/study8677/Readme.skill/discussions)。

## 🤝 想贡献？

- **跑出有趣画像** → 截图发 [Discussions › Show your profile](https://github.com/study8677/Readme.skill/discussions)，会被收入主页 Gallery
- **支持别的 AI 工具** → 提 Issue 告诉我数据路径，照 [SKILL.md Step 2/3](./skills/readme-skill/SKILL.md) 的范式 PR
- **改进金句 / 徽章逻辑** → 直接改 [SKILL.md Step 8b](./skills/readme-skill/SKILL.md) 里的 Tone A-F 或徽章触发条件
- **翻译成你的语言** → 目前有中英文，欢迎日 / 韩 / 葡 / 西 PR

## ❓ FAQ

<details>
<summary><b>会上传我的对话记录吗？</b></summary>

独立运行年报脚本无需联网，也不读取对话正文。完整画像可能分析对话内容，AI 代理的网络与留存行为取决于你的服务配置。若只想预览，请用 `--demo`。

</details>

<details>
<summary><b>没用过 Codex 怎么办？</b></summary>

没问题。skill 内置降级策略：没有 `~/.codex/state_5.sqlite` 就跳过 Codex 章节，只用 Claude 数据生成。报告照样能跑。

</details>

<details>
<summary><b>生成出来的项目名我不想让人看见</b></summary>

默认就是脱敏的。项目变「项目 A/B/C」，私有仓变 `Private Repo X`。如果你想要真名，加一句「私人版」。

</details>

<details>
<summary><b>能不能不用 Claude Code，直接用 ChatGPT / Cursor 跑？</b></summary>

理论上可以 —— SKILL.md 是 markdown 写的 AI 指令集，**任何能调用文件读取和 shell 工具的 agent 都能跑**。但目前只在 Claude Code 和 Codex CLI 上充分测试过。欢迎拿去其他 agent 试，结果发我 issue。

</details>

<details>
<summary><b>跑一次大概多久？</b></summary>

一般 2-5 分钟。主要耗时在 `gh api graphql` 拉 GitHub 数据 + Claude 在大量 jsonl 上做 jq 聚合。生成海报需要额外 20-40 秒。

</details>

<details>
<summary><b>年报脚本和完整画像分别做什么？</b></summary>

年报脚本按固定口径生成可复核的月度表格和海报。完整画像由 AI 助手结合授权数据解释工作节奏和协作习惯。详见 [技能说明](./skills/readme-skill/SKILL.md)。

</details>

## 💌 致谢 & 友链

- 🎉 2026-05-08 入选 [阮一峰《科技爱好者周刊》第 395 期](https://www.ruanyifeng.com/blog/2026/05/weekly-issue-395.html)「AI 相关」板块 —— 感谢阮老师！
- 🐧 在 [Linux Do](https://linux.do/) 收获大量反馈与早期种子用户
- 💜 致敬 Claude Code 团队和 Codex CLI 团队，让这种"AI 自我描述"成为可能

## ⭐ Star history

[![Stargazers over time](https://api.star-history.com/svg?repos=study8677/Readme.skill&type=Date)](https://star-history.com/#study8677/Readme.skill&Date)

## 📜 协议

[MIT](./LICENSE) —— 拿去随便用，记得改成自己仓库名。

---

<div align="center">

**用过觉得有用？给个 ⭐ 是对作者最大的鼓励。**

[⬆ 回到顶部](#readmeskill) · [📥 装一个](#-30-秒装上) · [💬 提 Issue](https://github.com/study8677/Readme.skill/issues) · [💡 开 Discussion](https://github.com/study8677/Readme.skill/discussions)

</div>

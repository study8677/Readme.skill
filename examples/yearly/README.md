# 年度回顾 · 先看一份完全虚构的例子

[English](README.en.md) · [中文海报 PNG](demo_year_20261212_zh.png) · [海报源文件 SVG](demo_year_20261212_zh.svg) · [逐月报告](demo_year_20261212_zh.md)

这份模拟年报截至 2026 年 12 月 12 日。按会话开始日期去重后有 **192 个活跃日**，共 546 次新会话。10 月最活跃，有 26 天。12 月没有提交记录，因此 352 次本地提交只覆盖 11 个月。你可以用[原始月度数字](../../skills/readme-skill/scripts/year_demo.json)逐项复算。

## 不装插件就能试

在仓库根目录用 Python 3.9 或更新版本运行。默认在 `output/` 里生成中英文 Markdown 和 SVG，文件名包含截止日期。重复运行时用 `--out output/second` 另选目录，工具不会覆盖已有文件。

```sh
python3 skills/readme-skill/scripts/year_report.py --demo
```

`--demo` 只读随附的模拟数字，不查 GitHub、会话、环境配置或个人项目。海报和报告都标有“模拟数据”。也可以只生成中文版 `--lang zh`，或加 `--no-poster` 只要 Markdown。

## 用自己的数字

### 方式一 · 指定月度汇总

将下面的**格式示例**换成自己的数字，保存为 `output/months.json`。日期为本地截止日，含当天。使用两位月份，允许跳过没有记录的月份。每行保留三个键，缺失值写 `null`，只有确认没有活动时才写 `0`。

JSON 文件使用 UTF-8 编码，大小不得超过 64 KiB（65,536 字节，含上限）。三个计数字段均须为 `null` 或 0 到 999,999 之间的整数（含两端）。`active_days` 还不得超过该月的自然日数（截止月份只计至截止日，含当天）。

```json
{
  "through": "2025-12-31",
  "months": {
    "01": {"active_days": 12, "sessions": 25, "commits": 17},
    "02": {"active_days": 9, "sessions": 19, "commits": null}
  }
}
```

```sh
python3 skills/readme-skill/scripts/year_report.py --input output/months.json --lang zh
```

| 字段 | 统计口径 |
|---|---|
| `active_days` | 按会话创建日期去重。同一天使用两个工具也只算一天。至少一个月要有该值 |
| `sessions` | 新建会话总数。同一会话跨天继续使用只记一次 |
| `commits` | 另行汇总的本地 Git 提交，独立于 AI 使用量。多个检出需去重 |

当某个月的 `active_days` 和 `sessions` 都有记录时，`sessions` 必须不少于 `active_days`，且零值必须一致（两者同为 `0` 或同为正整数），否则脚本会因 `active_days and sessions disagree` 拒绝该文件。某项统计未知时请写 `null`，不要自行补 `0`。

- 无效：`{"active_days": 2, "sessions": 1, "commits": null}`（会话数少于活跃天数）
- 有效：`{"active_days": 1, "sessions": 2, "commits": null}`（修正后的计数）、`{"active_days": 0, "sessions": 0, "commits": null}`（确认无活动），或 `{"active_days": 2, "sessions": null, "commits": null}`（会话数未知）

只有月度计数时，无法从各个工具的活跃天数推算跨工具的日期并集。请先按日期去重，或分工具出报告。不要把提示词、标题、账号、项目路径等写进 JSON。脚本会拒绝额外字段、负数、重复键、超出日期范围的计数及未来截止日。

### 方式二 · 仅统计 Codex 创建时间

可选。请先关闭使用该数据库的应用，在独立终端运行。把路径替换为自己的、干净关闭的 SQLite 数据库。示例针对仓库文档中的 `threads.created_at` 整数秒格式，其他版本可能使用不同结构。

```sh
python3 skills/readme-skill/scripts/year_report.py --codex-db "$HOME/.codex/state_5.sqlite" --lang zh
```

默认统计本年 1 月 1 日至本地今天。加 `--year 2025` 可指定过去的完整自然年。脚本以只读模式打开指定数据库，在 SQL 中按本地日期聚合，仅读取会话创建时间这一列。不会读取标题、消息、仓库路径或 Git 历史。保存的线程可能包括自动化任务，不能据此估算人工工时。没有记录的月份和提交数记为未知。

如果数据库仍有非空的 WAL 或回滚日志，工具会停止。请使用干净关闭的数据库或月度数字，保留原有日志文件。报告只反映已保留的记录。不要把数据库或真实的月度输入提交到仓库。

## 分享与复核

- 核对海报上的截止日、记录覆盖范围和逐月明细。单独运行渲染器无需联网。若让 AI 助手操作，助手的数据处理取决于其配置。
- [中文 PNG](demo_year_20261212_zh.png) 和 [英文 PNG](demo_year_20261212_en.png) 仅用于展示模拟数据。转换自己的 SVG 时，在 macOS 上可运行 `sips -s format png output/demo_year_20261212_zh.svg --out output/preview.png`，路径换成刚刚生成的文件。
- 运行 `python3 -m unittest discover -s tests -v` 可验证模拟输出、缺失值处理、日期边界和临时数据库读取。测试不访问真实会话。

"""Render an annual Markdown report and SVG from monthly counts only. Python 3.9+."""

import argparse
import calendar
import json
import os
import sqlite3
from contextlib import ExitStack, closing
from datetime import date
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

FIELDS = ("active_days", "sessions", "commits")
DEMO = Path(__file__).with_name("year_demo.json")
MAX_INPUT_BYTES = 65536


def read_monthly_json(path):
    if not path.is_file():
        raise ValueError("expected a local JSON file up to 64 KiB")
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("expected a local JSON file up to 64 KiB")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("expected UTF-8 encoded JSON") from None


def reject_constant(value):
    raise ValueError("non-finite numbers are not valid JSON")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse(raw, *, today=None):
    """Allow an ISO date, month keys and non-negative integers or null. No free text."""
    try:
        data = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    except (json.JSONDecodeError, RecursionError):
        raise ValueError("expected one JSON object") from None
    if not isinstance(data, dict) or set(data) != {"through", "months"}:
        raise ValueError("expected exactly through and months")
    try:
        through = date.fromisoformat(data["through"])
        if through.isoformat() != data["through"]:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("through must be YYYY-MM-DD") from None
    if today and through > today:
        raise ValueError("through cannot be in the future")
    months = data["months"]
    allowed = {f"{m:02}" for m in range(1, through.month + 1)}
    if not isinstance(months, dict) or not months or not set(months) <= allowed:
        raise ValueError("use month keys from 01 through the cutoff month")
    for key, row in months.items():
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError("each row needs active_days, sessions and commits only")
        for value in row.values():
            if value is not None and (type(value) is not int or not 0 <= value <= 999999):
                raise ValueError("counts must be integers from 0 to 999999 or null")
        days, sessions = row["active_days"], row["sessions"]
        last = through.day if int(key) == through.month else calendar.monthrange(through.year, int(key))[1]
        if days is not None and days > last:
            raise ValueError("active_days exceeds elapsed calendar days in a month")
        if days is not None and sessions is not None and (days > sessions or bool(days) != bool(sessions)):
            raise ValueError("active_days and sessions disagree")
    rows = [months.get(f"{m:02}", dict.fromkeys(FIELDS)) for m in range(1, through.month + 1)]
    if not any(row["active_days"] is not None for row in rows):
        raise ValueError("at least one month of active_days is needed for this chart")
    return through, rows


def codex_counts(path, year, today):
    """Read only a closed SQLite database and aggregate the created_at column in place."""
    if not 1970 <= year <= today.year:
        raise ValueError("choose a year between 1970 and the current local year")
    through = min(date(year, 12, 31), today)
    if not path.is_file():
        raise ValueError("supply a closed local Codex database")
    path = path.resolve(strict=True)
    # Immutable SQLite connections ignore pending WAL entries. Fail visibly instead.
    for suffix in ("-wal", "-journal"):
        sidecar = Path(str(path) + suffix)
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("database has a journal. Use a cleanly closed database or monthly counts")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='threads'").fetchone():
            raise ValueError("expected a threads table")
        columns = db.execute("PRAGMA table_info(threads)")
        if not any(column[1].lower() == "created_at" for column in columns):
            raise ValueError("expected a closed SQLite database with threads.created_at in Unix seconds")
        # Reject unknown timestamp layouts rather than treating them as empty months.
        if db.execute("""SELECT 1 FROM threads WHERE typeof(created_at) != 'integer'
                         OR created_at NOT BETWEEN 0 AND 253402300799 LIMIT 1""").fetchone():
            raise ValueError("expected threads.created_at in integer Unix seconds")
        counts = db.execute(
            """
            WITH starts AS (
                SELECT date(created_at, 'unixepoch', 'localtime') AS day FROM threads
            )
            SELECT substr(day, 6, 2), COUNT(DISTINCT day), COUNT(*)
            FROM starts WHERE day BETWEEN ? AND ? GROUP BY 1
        """,
            (date(year, 1, 1).isoformat(), through.isoformat()),
        )
        months = {
            key: {"active_days": days, "sessions": sessions, "commits": None}
            for key, days, sessions in counts
        }
    if not months:
        raise ValueError("no dated Codex threads in this year")
    return parse(json.dumps({"through": through.isoformat(), "months": months}), today=today)


def stats(rows, field):
    known = [row[field] for row in rows if row[field] is not None]
    return (sum(known) if known else None), len(known)


def number(value):
    return "—" if value is None else f"{value:,}"


def markdown(through, rows, zh, demo, codex=False):
    def tr(cn, en):
        return cn if zh else en

    labels = [tr("活跃天数", "Active days"), tr("新会话", "New sessions"), tr("本地提交", "Local commits")]
    title = tr("AI 编程年度回顾", "AI coding year in review")
    note = (
        tr("模拟数据 · 所有数字均为虚构。", "Synthetic demo · All counts are fictional.")
        if demo
        else tr(
            "数据来自用户提供的月度汇总。分享前请复核统计范围。",
            "Based on supplied monthly counts. Check the scope before sharing.",
        )
    )
    if codex:
        note = tr(
            "仅统计本地 Codex 数据库保存的会话创建时间，可能包含自动化任务。缺失月份和本地提交均标为未知。",
            "Counts use stored Codex thread creation times only and may include automation. Missing months and local commits are unknown.",
        )
    table = [
        f"# {through.year} · {title}",
        "",
        f"> {note}",
        "",
        f"{through.year}-01-01 — {through.isoformat()} · " + tr("含截止日", "inclusive"),
        "",
        "| " + tr("指标 | 已记录合计 | 有数据的月份", "Measure | Recorded total | Months with data") + " |",
        "|---|---:|---:|",
    ]
    for label, field in zip(labels, FIELDS):
        total, count = stats(rows, field)
        table.append(f"| {label} | {number(total)} | {count}/{len(rows)} |")
    high = max(row["active_days"] or 0 for row in rows)
    if high:
        peaks = ", ".join(f"{i:02}" for i, row in enumerate(rows, 1) if row["active_days"] == high)
        table += [
            "",
            tr(
                f"在有记录的月份里，活跃天数最多的是 {peaks} 月，达到 {high} 天。",
                f"The highest recorded count was {high} active {'day' if high == 1 else 'days'} (month {peaks}).",
            ),
        ]
    comparable = [r for r in rows if None not in (r["sessions"], r["active_days"])]
    comparable_days = sum(r["active_days"] for r in comparable)
    if comparable_days:
        sessions = sum(r["sessions"] for r in comparable)
        rate = sessions / comparable_days
        table += [
            "",
            tr(
                f"按两项都有记录的 {len(comparable)} 个月计算，{comparable_days} 个活跃日共发起 {sessions} 次新会话，平均每个活跃日 {rate:.2f} 次。",
                f"Across {len(comparable)} {'month' if len(comparable) == 1 else 'months'} with both measures, {sessions} new {'session' if sessions == 1 else 'sessions'} over {comparable_days} active {'day' if comparable_days == 1 else 'days'} averaged {rate:.2f} starts per active day.",
            ),
        ]
    table += [
        "",
        "## " + tr("逐月核对", "Monthly breakdown"),
        "",
        "| " + " | ".join([tr("月份", "Month")] + labels) + " |",
        "|---|---:|---:|---:|",
    ]
    for month, row in enumerate(rows, 1):
        table.append(f"| {through.year}-{month:02} | " + " | ".join(number(row[f]) for f in FIELDS) + " |")
    table += [
        "",
        tr(
            "每个有新 AI 编程会话的本地日期只计一次。同一天启动多个会话仍算一天。本地提交单独统计，无法据此判断 AI 对提交的贡献。",
            "A local date counts once if at least one AI coding session started that day. Local commits are counted separately. These counts cannot establish how much of the work came from AI.",
        ),
        "",
        tr(
            "“—”表示缺少记录。合计只加有数据的月份，不补零，不按全年推算。截止月仅统计到所示日期。",
            "A dash means missing data. Totals use recorded months only, with no extrapolation or zero filling. The last month ends on the cutoff date.",
        ),
        "",
    ]
    return "\n".join(table)


def poster(through, rows, zh, demo, codex=False):
    """A block represents one active day, not a particular calendar date."""

    def tr(cn, en):
        return cn if zh else en

    ink, muted, lime, blue = "#F5F6EC", "#B6BECE", "#D4FD72", "#95ADFF"
    title = tr("AI 编程年度回顾", "AI coding year in review")
    source = tr("模拟数据", "SYNTHETIC DEMO") if demo else tr("月度汇总", "MONTHLY TOTALS")
    if codex:
        source = tr("Codex 会话", "CODEX THREADS")
    active, coverage = stats(rows, "active_days")
    sessions_total, sessions_count = stats(rows, "sessions")
    commits_total, commits_count = stats(rows, "commits")
    total_months = len(rows)
    month_word = "month" if total_months == 1 else "months"

    def partial_coverage(total, count):
        if total is None or count >= total_months:
            return ""
        return tr(
            f"（有记录的月份 {count} / {total_months}）",
            f" ({count} / {total_months} {month_word} recorded)",
        )

    if codex:
        ratio = f"{sessions_total / active:.2f}" if active and sessions_total is not None else None
        secondary_desc = tr(
            f"每活跃日会话数：{'无记录' if ratio is None else ratio}。",
            f"Starts per active day: {'unavailable' if ratio is None else ratio}.",
        )
    else:
        secondary_desc = tr(
            f"本地提交：{'无记录' if commits_total is None else f'{commits_total:,}'}{partial_coverage(commits_total, commits_count)}。",
            f"Local commits: {'unavailable' if commits_total is None else f'{commits_total:,}'}{partial_coverage(commits_total, commits_count)}.",
        )
    sessions_desc = tr(
        f"新会话：{'无记录' if sessions_total is None else f'{sessions_total:,}'}{partial_coverage(sessions_total, sessions_count)}。",
        f"New sessions: {'unavailable' if sessions_total is None else f'{sessions_total:,}'}{partial_coverage(sessions_total, sessions_count)}.",
    )
    description = tr(
        f"截至 {through.isoformat()}：已记录 {active} 个活跃日，覆盖 {coverage} 个月。{sessions_desc}{secondary_desc}",
        (
            f"Through {through.isoformat()}: {active} recorded active "
            f"{'day' if active == 1 else 'days'} across {coverage} "
            f"{'month' if coverage == 1 else 'months'}. {sessions_desc} {secondary_desc}"
        ),
    )
    monthly_days = []
    for month, row in enumerate(rows, 1):
        days = row["active_days"]
        if zh:
            monthly_days.append(f"{month}月无记录" if days is None else f"{month}月{days}天")
        else:
            value = "unavailable" if days is None else f"{days} {'day' if days == 1 else 'days'}"
            monthly_days.append(f"{calendar.month_name[month]}, {value}.")
    description += tr(
        "每月活跃天数为" + "，".join(monthly_days) + "。",
        " Active days by month. " + " ".join(monthly_days),
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920" role="img">',
        f"<title>{through.year} · {title} · {source}</title><desc>{escape(description)}</desc>",
        '<rect width="1080" height="1920" fill="#111727"/>',
        '<g font-family="Arial, PingFang SC, Microsoft YaHei, sans-serif">',
    ]

    def text(x, y, value, size, fill=ink, weight=500, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    def rect(x, y, width, height, fill, radius=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>')

    # Brand and date. The source label remains visible when a card is shared separately.
    for i in range(3):
        rect(70 + 18 * i, 76 - 8 * i, 12, 21 + 8 * i, lime, 3)
    text(138, 96, "Readme.skill", 38, ink, 700)
    rect(710, 43, 300, 72, "#33354B", 36)
    text(860, 90, source, 27, "#FFCC9F", 700, "middle")
    rect(70, 155, 940, 2, "#424A60")
    text(70, 260, through.year, 78, blue, 700)
    text(1010, 250, title, 49, ink, 700, "end")
    text(70, 324, f"{through.year}-01-01   —   {through.isoformat()}", 33, muted)

    text(55, 610, active, 294, lime, 700)
    peak = max(row["active_days"] or 0 for row in rows)
    leaders = [m for m, row in enumerate(rows, 1) if row["active_days"] == peak]
    if coverage > 1 and len(leaders) == 1:
        month = leaders[0]
        text(1008, 464, tr("活跃天数最多的月份", "Highest recorded month"), 30, muted, 500, "end")
        text(
            1010,
            553,
            tr(
                f"{month} 月 · {peak} 天",
                f"{calendar.month_abbr[month]} · {peak} " + ("day" if peak == 1 else "days"),
            ),
            54,
            blue,
            700,
            "end",
        )
    text(
        70,
        702,
        tr(
            "天发起了新的 AI 编程会话",
            "day with new AI coding sessions" if active == 1 else "days with new AI coding sessions",
        ),
        53,
        ink,
        700,
    )
    text(
        72,
        768,
        tr(
            f"按会话开始日期去重，覆盖 {coverage} / {len(rows)} 个月",
            f"Active-day coverage   {coverage} / {len(rows)} {'month' if len(rows) == 1 else 'months'}",
        ),
        32,
        muted,
    )
    rect(70, 827, 940, 2, "#424A60")
    text(70, 911, tr("每月活跃天数", "Active days by month"), 44, ink, 700)
    text(1010, 908, tr("每格 1 天", "1 block = 1 day"), 30, muted, 500, "end")

    for i in range(12):
        x = 75 + i * 79
        if i < len(rows):
            value = rows[i]["active_days"]
            color = lime if value and value == peak else blue
            for day in range(31):
                fill = color if value is not None and day < value else "#293248"
                rect(x, 1352 - day * 12, 60, 8, fill, 2)
            text(x + 30, 974, number(value), 32, color if value is not None else muted, 700, "middle")
        text(x + 30, 1419, f"{i + 1:02}", 30, muted if i < len(rows) else "#626D88", 500, "middle")

    rect(70, 1473, 940, 2, "#424A60")
    for x, field, label in (
        (70, "sessions", tr("新会话", "New sessions")),
        (565, "commits", tr("本地提交", "Local commits")),
    ):
        total, count = stats(rows, field)
        if codex and field == "commits":
            sessions_total, _ = stats(rows, "sessions")
            ratio = f"{sessions_total / active:.2f}" if active and sessions_total is not None else "—"
            text(x, 1558, tr("每活跃日会话数", "Starts per active day"), 39, ink, 700)
            text(x, 1664, ratio, 85, ink, 700)
            text(x, 1727, tr("仅统计 Codex 记录", "Codex records only"), 30, muted)
            continue
        text(x, 1558, label, 39, ink, 700)
        size = min(92, 690 // max(1, len(number(total))))
        text(x, 1664, number(total), size, ink, 700)
        text(
            x,
            1727,
            tr(
                f"有记录的月份  {count} / {len(rows)}",
                f"{count} / {len(rows)} {'month' if len(rows) == 1 else 'months'} recorded",
            ),
            30,
            muted,
        )

    rect(70, 1789, 940, 2, "#424A60")
    text(70, 1860, "github.com/study8677/Readme.skill", 30, muted)
    text(1010, 1860, tr("仅合计已记录数据", "Recorded totals only"), 29, muted, 500, "end")
    svg.append("</g></svg>")
    result = "\n".join(svg) + "\n"
    ElementTree.fromstring(result)
    return result


def remove_created_file(target, created):
    """Leave a replacement alone if another writer took over the name."""
    try:
        if os.path.samestat(target.lstat(), created):
            target.unlink()
    except FileNotFoundError:
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="use the bundled synthetic example")
    source.add_argument("--input", type=Path, help="local JSON of monthly counts")
    source.add_argument("--codex-db", type=Path, help="closed Codex SQLite database, timestamps only")
    parser.add_argument("--year", type=int, help="local calendar year for --codex-db (default current year)")
    parser.add_argument("--lang", choices=("zh", "en", "both"), default="both")
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--no-poster", action="store_true")
    args = parser.parse_args(argv)
    try:
        codex = args.codex_db is not None
        if codex:
            today = date.today()
            year = args.year if args.year is not None else today.year
            through, rows = codex_counts(args.codex_db, year, today)
            prefix = "codex_"
        else:
            if args.year is not None:
                raise ValueError("--year only applies to --codex-db")
            path = DEMO if args.demo else args.input
            through, rows = parse(read_monthly_json(path), today=None if args.demo else date.today())
            prefix = "demo_" if args.demo else ""
        stem = prefix + "year_" + through.isoformat().replace("-", "")
        outputs = {}
        for lang in ("zh", "en") if args.lang == "both" else (args.lang,):
            outputs[args.out / f"{stem}_{lang}.md"] = markdown(through, rows, lang == "zh", args.demo, codex)
            if not args.no_poster:
                outputs[args.out / f"{stem}_{lang}.svg"] = poster(
                    through, rows, lang == "zh", args.demo, codex
                )
        if (args.out.exists() or args.out.is_symlink()) and not args.out.is_dir():
            raise ValueError("--out must be a directory")
        args.out.mkdir(parents=True, exist_ok=True)
        for target in outputs:
            if target.exists() or target.is_symlink():
                raise ValueError("output already exists. Select a fresh directory with --out")
        with ExitStack() as rollback:
            for target, content in outputs.items():
                with target.open("x", encoding="utf-8", newline="\n") as stream:
                    # Register only successful exclusive creates, before writing or flushing.
                    rollback.callback(remove_created_file, target, os.fstat(stream.fileno()))
                    stream.write(content)
            rollback.pop_all()
        for target in outputs:
            try:
                print(target)
            except UnicodeEncodeError:
                # A legacy console may not be able to display the output directory.
                print(ascii(str(target)))
    except sqlite3.Error:
        parser.error("expected a closed SQLite database with threads.created_at in Unix seconds")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

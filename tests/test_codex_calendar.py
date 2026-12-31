"""Execute documented Codex SQL using only synthetic in-memory sessions."""

import os
import re
import sqlite3
import subprocess
import sys
import time
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"


def timestamp(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp())


class CodexCalendarTests(unittest.TestCase):
    def queries(self, zone, **window):
        section = SKILL.read_text(encoding="utf-8").split("### 3.1 ", 1)[1].split("### 3.2 ", 1)[0]
        snippet, = re.findall(r"```bash\n(.*?)\n```", section, re.DOTALL)
        # Capture the actual expanded SQL. No sqlite3 CLI or real database needed.
        result = subprocess.run(
            ["bash", "-eu"],
            input='python3() { "$PYTHON" "$@"; }\nreadme_sqlite() { printf "%s\\0" "$2"; }\n' + snippet,
            env={"PYTHON": sys.executable, "HOME": "/synthetic", "TZ": zone, **window},
            capture_output=True, encoding="utf-8", check=True,
        )
        self.assertEqual(result.stderr, "")
        queries = result.stdout.split("\0")[:-1]
        self.assertEqual(len(queries), 12)
        return queries

    def test_window_applies_to_all_queries_across_dst(self):
        for start, end, first, after in (
            ("2024-03-10", "2024-03-11", "2024-03-10T05:00:00", "2024-03-11T04:00:00"),
            ("2024-11-03", "2024-11-04", "2024-11-03T04:00:00", "2024-11-04T05:00:00"),
        ):
            with self.subTest(start=start), closing(sqlite3.connect(":memory:")) as db:
                zone = "America/New_York"
                queries = self.queries(zone, WINDOW_REQUESTED="1", REPORT_START=start, REPORT_END_EXCL=end)
                db.execute("""CREATE TABLE threads(created_at, tokens_used, model, reasoning_effort,
                                                   cwd, title, first_user_message, cli_version)""")
                first_ts, after_ts = timestamp(first), timestamp(after)
                db.executemany("INSERT INTO threads VALUES (?, 50, ?, ?, ?, ?, ?, ?)", [
                    (stamp,) + (label,) * 6 for stamp, label in (
                        (first_ts - 1, "before"), (first_ts, "start"),
                        (after_ts - 1, "last"), (after_ts, "after"),
                    )
                ])
                actual = [db.execute(sql).fetchall() for sql in queries]
                self.assertEqual(actual[0], [(2, 100, first_ts, after_ts - 1)])
                db.execute("DELETE FROM threads WHERE model IN ('before', 'after')")
                self.assertEqual(actual, [db.execute(sql).fetchall() for sql in self.queries(zone)])

    def test_invalid_window_never_runs_unfiltered_sql(self):
        for start in ("", "bad", "2024-02-01", "2024-03-01"):
            with self.subTest(start=start), self.assertRaises(subprocess.CalledProcessError) as raised:
                self.queries("UTC", WINDOW_REQUESTED="1", REPORT_START=start, REPORT_END_EXCL="2024-02-01")
            self.assertEqual(raised.exception.stdout, "")
            self.assertIn("Invalid Codex report window", raised.exception.stderr)

    def check_calendar(self, zone, hours, days, months):
        queries = self.queries(zone)

        def query(prefix):
            sql, = [sql for sql in queries if sql.startswith(prefix)]
            return sql

        self.addCleanup(time.tzset)
        with patch.dict(os.environ, {"TZ": zone}):
            time.tzset()
            with closing(sqlite3.connect(":memory:")) as db:
                db.execute("CREATE TABLE threads(created_at INTEGER, tokens_used INTEGER, model TEXT)")
                db.executemany("INSERT INTO threads VALUES (?, ?, ?)", [
                    (timestamp("2024-01-31T16:30:00"), 100, "model-a"),
                    (timestamp("2024-02-01T02:30:00"), 200, "model-a"),
                ])
                hour_sql = query("SELECT strftime('%H'")
                day_sql = query("SELECT date(created_at")
                month_sql = query("SELECT strftime('%Y-%m'")
                self.assertEqual(db.execute(hour_sql).fetchall(), hours)
                actual_days = db.execute(day_sql).fetchall()
                self.assertEqual(sorted(actual_days), days)
                self.assertEqual(len({row[0] for row in actual_days}), len(days))
                actual_months = db.execute(month_sql).fetchall()
                self.assertEqual(actual_months, months)
                # Monthly grouping must preserve session and token/model totals.
                self.assertEqual(sum(row[1] for row in actual_months), 2)
                self.assertEqual(sum(row[2] for row in actual_months), 300)
                model_sql = query("SELECT COALESCE(NULLIF(model,''),'Codex")
                self.assertEqual(db.execute(model_sql).fetchall(), [("model-a", 2, 300)])

        time.tzset()

    def test_utc_plus_eight_calendar(self):
        self.check_calendar("UTC-8", [("00", 1), ("10", 1)],
                            [("2024-02-01", 2)], [("2024-02", 2, 300, "model-a")])

    def test_utc_calendar(self):
        self.check_calendar("UTC0", [("02", 1), ("16", 1)],
                            [("2024-01-31", 1), ("2024-02-01", 1)],
                            [("2024-01", 1, 100, "model-a"), ("2024-02", 1, 200, "model-a")])


if __name__ == "__main__":
    unittest.main()

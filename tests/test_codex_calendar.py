"""Execute documented Codex SQL using only synthetic in-memory sessions."""

import os
from pathlib import Path
import re
import sqlite3
import time
import unittest
from contextlib import closing
from datetime import datetime, timezone
from unittest.mock import patch


SKILL = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"


def timestamp(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp())


class CodexCalendarTests(unittest.TestCase):
    def query(self, prefix, window=False):
        queries = re.findall(r'readme_sqlite "\$CODEX_DB" "(SELECT.*?)"', SKILL.read_text(encoding="utf-8"), re.DOTALL)
        matches = [sql for sql in queries if sql.startswith(prefix)]
        self.assertEqual(len(matches), 1, prefix)
        sql = matches[0].replace("\\\n", " ")
        if window:
            # Apply the documented half-open Unix-second filter to the actual SQL.
            sql = sql.replace(
                "FROM threads", "FROM threads WHERE created_at >= ? AND created_at < ?"
            )
        return sql

    def check_calendar(self, zone, hours, days, months):
        self.addCleanup(time.tzset)
        with patch.dict(os.environ, {"TZ": zone}):
            time.tzset()
            with closing(sqlite3.connect(":memory:")) as db:
                db.execute("CREATE TABLE threads(created_at INTEGER, tokens_used INTEGER, model TEXT)")
                db.executemany("INSERT INTO threads VALUES (?, ?, ?)", [
                    (timestamp("2024-01-31T16:30:00"), 100, "model-a"),
                    (timestamp("2024-02-01T02:30:00"), 200, "model-a"),
                ])
                hour_sql = self.query("SELECT strftime('%H'")
                day_sql = self.query("SELECT date(created_at")
                month_sql = self.query("SELECT strftime('%Y-%m'")
                self.assertEqual(db.execute(hour_sql).fetchall(), hours)
                actual_days = db.execute(day_sql).fetchall()
                self.assertEqual(sorted(actual_days), days)
                self.assertEqual(len({row[0] for row in actual_days}), len(days))
                actual_months = db.execute(month_sql).fetchall()
                self.assertEqual(actual_months, months)
                # Monthly grouping must preserve session and token/model totals.
                self.assertEqual(sum(row[1] for row in actual_months), 2)
                self.assertEqual(sum(row[2] for row in actual_months), 300)
                model_sql = self.query("SELECT COALESCE(NULLIF(model,''),'Codex")
                self.assertEqual(db.execute(model_sql).fetchall(), [("model-a", 2, 300)])

                bounds = (timestamp("2024-01-31T16:30:00"), timestamp("2024-02-01T02:30:00"))
                # First session is exactly at the inclusive lower bound; second
                # is exactly at the exclusive upper bound, in either timezone.
                filtered = db.execute(self.query("SELECT strftime('%Y-%m'", True), bounds).fetchall()
                self.assertEqual(filtered, [(months[0][0], 1, 100, "model-a")])
                for prefix in ("SELECT strftime('%H'", "SELECT date(created_at"):
                    rows = db.execute(self.query(prefix, True), bounds).fetchall()
                    self.assertEqual(sum(row[1] for row in rows), 1)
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

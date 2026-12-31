"""Run the documented Cursor query against temporary composer headers."""

import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"
MAY = {"WINDOW_REQUESTED": "1", "REPORT_START": "2026-05-01", "REPORT_END_EXCL": "2026-06-01"}


class CursorComposerTests(unittest.TestCase):
    snippet: str

    @classmethod
    def setUpClass(cls):
        section = SKILL.read_text(encoding="utf-8").split("### 3e.2 ", 1)[1].split("### 3e.3 ", 1)[0]
        cls.snippet, = re.findall(r"^ *python3 [^\n]*<<'PY'\n.*?^PY$", section, re.MULTILINE | re.DOTALL)

    def run_snippet(self, path, tz="UTC", **window):
        return subprocess.run(
            ["bash", "-eu", "-c", 'python3() { "$PYTHON" "$@"; }\n' + self.snippet],
            env={"PATH": os.environ["PATH"], "PYTHON": sys.executable, "HOME": str(path.parent),
                 "CURSOR_GLOBAL": str(path), "TZ": tz, **window},
            capture_output=True, encoding="utf-8", check=False,
        )

    def run_headers(self, payload, tz="UTC", **window):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / "Cursor #1?%25.vscdb"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE ItemTable(key TEXT PRIMARY KEY, value BLOB)")
                if payload is not None:
                    db.execute("INSERT INTO ItemTable VALUES ('composer.composerHeaders', ?)", (payload,))
                db.commit()
            before = path.read_bytes()
            result = self.run_snippet(path, tz, **window)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(home).iterdir()), [path])
            return result

    def query(self, entries, tz="UTC", blob=False, **window):
        data = json.dumps({"allComposers": entries})
        result = self.run_headers(data.encode("utf-8") if blob else data, tz, **window)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertTrue(result.stdout.endswith("\n"))
        count, *lines = result.stdout.split("\n")[:-1]
        rows = [line.split("\t") for line in lines]
        for row in rows:
            self.assertEqual(len(row), 7)
        return int(count), rows

    def assert_unavailable(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "Cursor composer headers unavailable\n")

    def test_missing_corrupt_and_wrong_schema_headers(self):
        for payload in (None, b"\xff", "{broken", "[]", "{}", '{"allComposers": {}}'):
            with self.subTest(payload=payload):
                self.assert_unavailable(self.run_headers(payload))

    def test_symlink_loop_is_unavailable(self):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / "loop"
            path.symlink_to(path)
            self.assert_unavailable(self.run_snippet(path))

    def test_pending_write_does_not_return_stale_composers(self):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / "state.vscdb"
            with closing(sqlite3.connect(path)) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("CREATE TABLE ItemTable(key TEXT PRIMARY KEY, value TEXT)")
                db.execute("INSERT INTO ItemTable VALUES ('composer.composerHeaders', ?)",
                           ('{"allComposers":[]}',))
                db.commit()
                db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                db.execute("UPDATE ItemTable SET value = ?", ('{"allComposers":[{}]}',))
                db.commit()
                before = {p: p.read_bytes() for p in path.parent.iterdir()}
                self.assert_unavailable(self.run_snippet(path))
                self.assertEqual({p: p.read_bytes() for p in path.parent.iterdir()}, before)
            self.assertTrue(self.run_snippet(path).stdout.startswith("1\n"))

    def test_blob_skips_non_objects_and_falls_back_on_zero(self):
        entries: list[object] = [None, [], "text", 0, {"name": "May", "createdAt": 0, "lastUpdatedAt": "2026-05-02T00:00:00Z"}]
        for flags in ({}, MAY):
            with self.subTest(flags=flags):
                self.assertEqual(self.query(entries, blob=True, **flags),
                                 (1, [["May", "", "2026-05-02", "", "0", "0", ""]]))

    def test_iso_fractions_and_offsets_keep_creation_precedence(self):
        suffixes = (".5Z", ".12Z", ".1234Z", ".123456789Z", "z", "+0800", "+00")
        entries = [{"name": suffix, "createdAt": "2026-05-05T12:00:00" + suffix} for suffix in suffixes]
        entries.append({"name": "June", "createdAt": "2026-06-10T12:00:00.123456789Z",
                        "lastUpdatedAt": "2026-05-10T12:00:00Z"})
        count, rows = self.query(entries, **MAY)
        self.assertEqual(count, len(suffixes))
        self.assertEqual([(row[0], row[2]) for row in rows], [(s, "2026-05-05") for s in suffixes])

    def test_filters_before_counting_and_sampling(self):
        entries = [{"name": "June", "createdAt": "2026-06-10T12:00:00Z"}] * 300
        entries.append({"name": "May", "createdAt": "2026-05-10T12:00:00Z"})
        self.assertEqual(self.query(entries, **MAY), (1, [["May", "", "2026-05-10", "", "0", "0", ""]]))

    def test_total_is_uncapped_and_sample_keeps_input_order_in_both_modes(self):
        entries = [{"name": str(i), "createdAt": "2026-05-10T12:00:00Z"} for i in range(305)]
        entries.insert(0, {"name": "undated"})
        for flags, total, names in (({}, 306, ["undated"] + list(map(str, range(299)))),
                                    (MAY, 305, list(map(str, range(300))))):
            with self.subTest(flags=flags):
                count, rows = self.query(entries, **flags)
                self.assertEqual(count, total)
                self.assertEqual([row[0] for row in rows], names)

    def test_local_dates_on_both_sides_of_utc_midnight(self):
        for tz, stamp, expected in (
            ("Asia/Shanghai", "2026-04-30T16:30:00", "2026-05-01"),
            ("America/New_York", "2026-06-01T03:30:00", "2026-05-31"),
        ):
            with self.subTest(tz=tz):
                seconds = int(datetime.fromisoformat(stamp + "+00:00").timestamp())
                entries = [{"createdAt": value} for value in (stamp + "Z", seconds, seconds * 1000)]
                for flags in ({}, MAY):
                    count, rows = self.query(entries, tz, **flags)
                    self.assertEqual(count, 3)
                    self.assertEqual([row[2] for row in rows], [expected] * 3)

    def test_half_open_boundaries_and_timestamp_precedence(self):
        start, end = "2026-05-01T00:00:00+08:00", "2026-06-01T00:00:00+08:00"
        count, rows = self.query([
            {"name": "start", "createdAt": start, "lastUpdatedAt": end},
            {"name": "end", "createdAt": end, "lastUpdatedAt": start},
            {"name": "fallback", "createdAt": "bad", "lastUpdatedAt": start},
            {"name": "updated", "lastUpdatedAt": start},
        ], "Asia/Shanghai", **MAY)
        self.assertEqual(count, 3)
        self.assertEqual([(row[0], row[2]) for row in rows],
                         [(name, "2026-05-01") for name in ("start", "fallback", "updated")])

    def test_undated_entries_are_explicit_or_excluded(self):
        invalid: tuple[object, ...] = (
            None, 0, -1, True, False, "bad", "", [], {}, float("nan"), float("inf"), 10**80,
            "2026-05-05Z", "2026-05-05T12:00:00.5",
        )
        entries: list[dict[str, object]] = [{}]
        entries.extend({"createdAt": value} for value in invalid)
        count, rows = self.query(entries, WINDOW_REQUESTED="0")
        self.assertEqual(count, len(entries))
        self.assertEqual([row[2] for row in rows], ["unknown"] * count)
        self.assertEqual(self.query(entries, **MAY), (0, []))

    def test_metadata_columns_and_tsv_escaping(self):
        entry = {
            "name": "A\tB", "subtitle": "C\r\nD", "createdAt": "2026-05-13T10:00:00Z",
            "workspaceIdentifier": {"uri": {"path": "fallback", "fsPath": "/work\tspace"}},
            "totalLinesAdded": 12, "totalLinesRemoved": 8,
            "trackedGitRepos": [{"repoPath": "/a\nb"}, {}, {"repoPath": "/c"}],
        }
        _, rows = self.query([entry, {"workspaceIdentifier": {"uri": {"path": "/fallback"}}}])
        self.assertEqual(rows[0], [r"A\tB", r"C\r\nD", "2026-05-13", r"/work\tspace", "12", "8", r"/a\nb,/c"])
        self.assertEqual(rows[1][3], "/fallback")

    def test_unicode_line_breaks_and_invalid_metadata(self):
        entry = {
            "name": "a\\b\u2028c\u2029", "subtitle": "\v\f\x1c\x1d\x1e\x85",
            "totalLinesAdded": True, "totalLinesRemoved": "12",
            "trackedGitRepos": [None, {"repoPath": ""}, {"repoPath": 1}, {"repoPath": "/repo/a"}],
        }
        self.assertEqual(self.query([entry]), (1, [[
            r"a\\b\u2028c\u2029", r"\x0b\x0c\x1c\x1d\x1e\x85", "unknown", "", "0", "0", "/repo/a",
        ]]))

    def test_malformed_metadata_does_not_print_nested_messages_or_break_output(self):
        entry = {
            "name": {"body": "PRIVATE"}, "subtitle": ["PRIVATE"],
            "workspaceIdentifier": {"uri": {"fsPath": {"text": "PRIVATE"}, "path": "/project"}},
            "totalLinesAdded": float("inf"), "totalLinesRemoved": -2,
        }
        other = {"name": "a\ud800\x00", "totalLinesAdded": 1.5, "totalLinesRemoved": 2.0}
        self.assertEqual(self.query([entry, other]), (2, [
            ["", "", "unknown", "/project", "0", "0", ""],
            [r"a\ud800\x00", "", "unknown", "", "0", "2", ""],
        ]))
        self.assertEqual(self.run_headers('\ufeff{"allComposers":[]}').stdout, "0\n")

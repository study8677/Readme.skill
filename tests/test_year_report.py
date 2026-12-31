"""Regression checks with synthetic counts and temporary SQLite fixtures only."""

import importlib
import io
import json
import os
import re
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "examples/yearly"
SCRIPTS = ROOT / "skills/readme-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    report = importlib.import_module("year_report")


def counts(days=1, sessions=2, commits=None):
    return {"active_days": days, "sessions": sessions, "commits": commits}


def monthly(months, through="2024-02-29"):
    return json.dumps({"through": through, "months": months})


def read_desc(svg_text):
    desc = ElementTree.fromstring(svg_text).findtext("{http://www.w3.org/2000/svg}desc")
    if not desc:
        raise AssertionError("Expected a nonempty SVG description")
    return desc


class YearReportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.out = self.directory / "out"

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()):
            report.main([*args, "--out", str(self.out)])

    def make_db(self, times, name="synthetic #1.sqlite"):
        path = self.directory / name
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE threads(created_at INTEGER, title TEXT, first_user_message TEXT)")
            db.executemany(
                "INSERT INTO threads VALUES (?, 'SYNTHETIC-TITLE', 'MESSAGE-CANARY')", [(t,) for t in times]
            )
            db.commit()
        return path

    def test_demo_runs_without_database_or_network_and_matches_published_outputs(self):
        with patch("sqlite3.connect", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            self.run_cli("--demo")
        self.assertEqual(len(list(self.out.iterdir())), 4)
        for path in self.out.iterdir():
            with self.subTest(file=path.name):
                # Normalize only the checked-out fixture when Git uses CRLF.
                expected = (SAMPLES / path.name).read_text(encoding="utf-8")
                self.assertEqual(path.read_bytes(), expected.encode())
                text = path.read_text(encoding="utf-8")
                self.assertIn("模拟数据" if "_zh" in path.name else "synthetic demo", text.lower())
                for value in ("192", "546", "352", "2026-12-12"):
                    self.assertIn(value, text)
                if path.suffix == ".svg":
                    svg = ElementTree.fromstring(text)
                    self.assertEqual(svg.attrib["viewBox"], "0 0 1080 1920")
                    for node in svg.iter():
                        self.assertIn(node.tag.split("}")[-1], ("svg", "title", "desc", "rect", "text", "g"))
                        self.assertFalse(any(attr.endswith("href") for attr in node.attrib))
                    blocks = [
                        node
                        for node in svg.iter()
                        if node.get("width") == "60" and node.get("fill") in ("#D4FD72", "#95ADFF")
                    ]
                    self.assertEqual(len(blocks), 192)
                    png = (SAMPLES / path.with_suffix(".png").name).read_bytes()
                    self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
                    self.assertEqual(struct.unpack(">II", png[16:24]), (1080, 1920))

    def test_partial_coverage_keeps_missing_data_distinct_from_zero(self):
        through, rows = report.parse(monthly({"01": counts(0, 0, 0), "03": counts(2, 3)}, "2024-03-02"))
        self.assertEqual(report.stats(rows, "active_days"), (2, 2))
        self.assertEqual(report.stats(rows, "commits"), (0, 1))
        text = report.markdown(through, rows, False, False)
        self.assertIn("| 2024-01 | 0 | 0 | 0 |", text)
        self.assertIn("| 2024-02 | — | — | — |", text)
        self.assertIn("| 2024-03 | 2 | 3 | — |", text)
        self.assertIn("1.50", text)

    def test_ratio_uses_only_paired_months(self):
        through, rows = report.parse(monthly({"01": counts(4, None), "02": counts(2, 8)}))
        self.assertIn("4.00", report.markdown(through, rows, False, False))
        self.assertEqual(report.stats(rows, "commits"), (None, 0))

    def test_monthly_session_limit_does_not_cap_annual_total(self):
        months = {f"{month:02}": counts(days=28, sessions=999_999) for month in range(1, 13)}
        through, rows = report.parse(monthly(months, "2024-12-31"))
        self.assertIn("| New sessions | 11,999,988 | 12/12 |", report.markdown(through, rows, False, False))
        svg = ElementTree.fromstring(report.poster(through, rows, False, False))
        self.assertIn("11,999,988", [node.text for node in svg.iter("{http://www.w3.org/2000/svg}text")])

        del months["02"]
        through, rows = report.parse(monthly(months, "2024-12-31"))
        table = report.markdown(through, rows, False, False)
        self.assertIn("| New sessions | 10,999,989 | 11/12 |", table)
        self.assertIn("| 2024-02 | — | — | — |", table)

    def test_calendar_and_counter_validation(self):
        report.parse(monthly({"02": counts(29, 29)}))
        for raw in (
            monthly({"02": counts(28, 28)}, "2025-02-29"),
            monthly({"02": counts(29, 29)}, "2025-02-28"),
            monthly({"02": counts(2, 2)}, "2024-02-01"),
            monthly({"03": counts()}),
            monthly({"01": counts(2, 1)}),
            monthly({"01": counts(0, 1)}),
            monthly({"01": counts(None, None)}),
            monthly({"01": counts(1, False)}),
            monthly({"01": counts(sessions=1_000_000)}),
            monthly({"01": counts(commits=-1)}),
            monthly({"01": counts(commits=2.5)}),
            monthly({"01": counts()}, "2024-02-30"),
            monthly({"01": counts()}, "2024-02-29").replace('"months":', '"months": {}, "months":'),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                report.parse(raw)
        with self.assertRaises(ValueError):
            report.parse(monthly({"02": counts()}), today=date(2024, 2, 28))

    def test_boolean_nonfinite_and_out_of_range_counts(self):
        for field in report.FIELDS:
            for value in (True, False, 1000000):
                row = counts(1, 1, 1)
                row[field] = value
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "integers"):
                    report.parse(monthly({"01": row}))
        for token in ("NaN", "Infinity", "-Infinity"):
            raw = monthly({"01": counts(commits=None)}).replace("null", token)
            with self.subTest(token=token), self.assertRaisesRegex(ValueError, "non-finite"):
                report.parse(raw)

    def test_all_zero_month_is_recorded_without_peak_or_rate(self):
        through, rows = report.parse(monthly({"01": counts(0, 0, 0)}, "2024-01-31"))
        md = report.markdown(through, rows, False, False)
        self.assertIn("| Active days | 0 | 1/1 |", md)
        self.assertIn("| 2024-01 | 0 | 0 | 0 |", md)
        self.assertNotIn("highest recorded", md)
        self.assertNotIn("averaged", md)
        svg = ElementTree.fromstring(report.poster(through, rows, False, False))
        self.assertIn("0 recorded active days across 1 month. New sessions: 0. Local commits: 0.",
                      svg.findtext("{*}desc") or "")
        self.assertFalse(any(rect.get("width") == "60" and rect.get("fill") != "#293248"
                             for rect in svg.findall(".//{*}rect")))

    def test_max_counts_and_leap_day_render_in_both_formats(self):
        through, rows = report.parse(monthly({"02": counts(29, 999999, 999999)}))
        self.assertEqual(through, date(2024, 2, 29))
        self.assertIn("| 2024-02 | 29 | 999,999 | 999,999 |", report.markdown(through, rows, False, False))
        svg = ElementTree.fromstring(report.poster(through, rows, False, False))
        self.assertEqual(sum(node.text == "999,999" for node in svg.findall(".//{*}text")), 2)

    def test_nested_duplicate_month_and_metric_keys_produce_no_report(self):
        source = self.directory / "months.json"
        for duplicate, raw in (
            (
                "month",
                (
                    '{"through":"2024-02-29","months":{'
                    '"01":{"active_days":1,"sessions":2,"commits":0},'
                    '"01":{"active_days":1,"sessions":3,"commits":0}}}'
                ),
            ),
            (
                "metric",
                (
                    '{"through":"2024-02-29","months":{'
                    '"01":{"active_days":1,"sessions":2,"sessions":3,"commits":0}}}'
                ),
            ),
        ):
            with self.subTest(duplicate=duplicate):
                source.write_text(raw, encoding="utf-8")
                error = io.StringIO()
                with redirect_stderr(error), self.assertRaises(SystemExit) as caught:
                    self.run_cli("--input", str(source))
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("duplicate JSON key", error.getvalue())
                self.assertFalse(self.out.exists())

    def test_distinct_months_can_repeat_metric_names(self):
        source = self.directory / "months.json"
        source.write_text(
            '{"through":"2024-02-29","months":{'
            '"01":{"active_days":1,"sessions":2,"commits":0},'
            '"02":{"active_days":1,"sessions":3,"commits":0}}}',
            encoding="utf-8",
        )
        self.run_cli("--input", str(source), "--lang", "en", "--no-poster")
        table = (self.out / "year_20240229_en.md").read_text(encoding="utf-8")
        self.assertIn("| New sessions | 5 | 2/2 |", table)

    def test_unexpected_personal_fields_are_rejected_without_echo(self):
        for row in (dict(counts(), title="PRIVATE-CANARY"), counts(commits="PRIVATE-CANARY")):
            source = self.directory / "input.json"
            source.write_text(monthly({"01": row}), encoding="utf-8")
            error = io.StringIO()
            with redirect_stderr(error), self.assertRaises(SystemExit):
                self.run_cli("--input", str(source))
            self.assertNotIn("PRIVATE-CANARY", error.getvalue())
            self.assertFalse(self.out.exists())

    def test_single_language_markdown_only(self):
        source = self.directory / "input.json"
        source.write_text(monthly({"01": counts()}), encoding="utf-8")
        self.run_cli("--input", str(source), "--lang", "en", "--no-poster")
        self.assertEqual([path.name for path in self.out.iterdir()], ["year_20240229_en.md"])

    def test_monthly_input_with_utf8_bom(self):
        source = self.directory / "months.json"
        source.write_text(monthly({"01": counts(2, 3, 5)}), encoding="utf-8-sig")
        self.run_cli("--input", str(source), "--lang", "en", "--no-poster")
        table = (self.out / "year_20240229_en.md").read_text(encoding="utf-8")
        self.assertIn("| 2024-01 | 2 | 3 | 5 |", table)

    def test_non_ascii_output_path_with_legacy_console(self):
        out = self.directory / os.fsdecode("年报".encode())
        result = subprocess.run(
            [sys.executable, SCRIPTS / "year_report.py", "--demo", "--out", str(out)],
            env=dict(os.environ, PYTHONIOENCODING="ascii", PYTHONUTF8="1"),
            capture_output=True, check=True,
        )
        self.assertEqual(result.stderr, b"")
        lines = result.stdout.decode("ascii").splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual({path.name for path in out.iterdir()},
                         {path.name for path in SAMPLES.glob("demo_year_*") if path.suffix in (".md", ".svg")})
        for path in out.iterdir():
            self.assertTrue(any(path.name in line for line in lines))

    def test_codex_symlink_loop_reports_usage_error(self):
        path = self.directory / "loop"
        path.symlink_to(path)
        error = io.StringIO()
        with redirect_stderr(error), self.assertRaises(SystemExit) as exit_code:
            self.run_cli("--codex-db", str(path))
        self.assertEqual(exit_code.exception.code, 2)
        self.assertNotIn("Traceback", error.getvalue())
        self.assertFalse(self.out.exists())

    def test_bounded_read_even_if_file_grows_before_open(self):
        path = self.directory / "growing.json"
        path.write_bytes(b"{}")
        stream = io.BytesIO(monthly({"01": counts()}).encode().ljust(100000))
        with patch.object(Path, "open", return_value=stream) as opened, patch.object(
            stream, "read", wraps=stream.read
        ) as read:
            with self.assertRaisesRegex(ValueError, "64 KiB"):
                report.read_monthly_json(path)
            opened.assert_called_once_with("rb")
            read.assert_called_once_with(65537)

    def test_invalid_utf8_reports_no_input_bytes(self):
        source = self.directory / "invalid.json"
        source.write_bytes(b'{"private":"CANARY\xff"}')
        with self.assertRaisesRegex(ValueError, "^expected UTF-8 encoded JSON$"):
            report.read_monthly_json(source)
        error = io.StringIO()
        with redirect_stderr(error), self.assertRaises(SystemExit) as exit_code:
            self.run_cli("--input", str(source))
        self.assertEqual(exit_code.exception.code, 2)
        self.assertIn("expected UTF-8", error.getvalue())
        for detail in ("CANARY", "0xff", "Traceback"):
            self.assertNotIn(detail, error.getvalue())
        self.assertFalse(self.out.exists())

    def test_out_must_be_a_directory(self):
        file = self.directory / "file"
        file.write_bytes(b"keep")
        broken = self.directory / "broken"
        broken.symlink_to(self.directory / "missing")
        for path in (file, broken):
            with self.subTest(path=path):
                self.out = path
                error = io.StringIO()
                with redirect_stderr(error), self.assertRaises(SystemExit) as exit_code:
                    self.run_cli("--demo")
                self.assertEqual(exit_code.exception.code, 2)
                self.assertIn("--out must be a directory", error.getvalue())
                self.assertNotIn("Traceback", error.getvalue())
        self.assertEqual(file.read_bytes(), b"keep")
        self.assertTrue(broken.is_symlink())
        self.assertFalse(broken.exists())

    def test_partial_write_rolls_back_created_files_without_printing_success(self):
        self.out.mkdir()
        unrelated = self.out / "unrelated"
        unrelated.write_bytes(b"keep")
        original_open = Path.open

        def fail_second_write(path, mode="r", **kwargs):
            stream = original_open(path, mode, **kwargs)
            if mode == "x" and path.name.endswith("_zh.svg"):
                write = stream.write

                def interrupted(content):
                    write(content[:10])
                    raise OSError("simulated disk full")

                stream.write = interrupted
            return stream

        output, error = io.StringIO(), io.StringIO()
        failing_open = patch.object(Path, "open", fail_second_write)
        with failing_open, redirect_stdout(output), redirect_stderr(error), self.assertRaises(SystemExit) as exit_code:
            report.main(["--demo", "--out", str(self.out)])
        self.assertEqual(exit_code.exception.code, 2)
        self.assertIn("simulated disk full", error.getvalue())
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(list(self.out.iterdir()), [unrelated])
        self.assertEqual(unrelated.read_bytes(), b"keep")

    def test_concurrent_create_after_preflight_is_preserved(self):
        collision = self.out / "demo_year_20261212_en.md"
        original_open = Path.open

        def racing_open(path, mode="r", **kwargs):
            if mode == "x" and path == collision:
                with original_open(path, "wb") as stream:
                    stream.write(b"another writer")
            return original_open(path, mode, **kwargs)

        with patch.object(Path, "open", racing_open), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("--demo")
        self.assertEqual(list(self.out.iterdir()), [collision])
        self.assertEqual(collision.read_bytes(), b"another writer")

    def test_rollback_preserves_replacement_of_an_earlier_output(self):
        first = self.out / "demo_year_20261212_zh.md"
        replacement = self.directory / "replacement"
        replacement.write_bytes(b"another writer")
        original_open = Path.open

        def racing_open(path, mode="r", **kwargs):
            if mode == "x" and path.name.endswith("_en.md"):
                replacement.replace(first)
                raise OSError("simulated disk full")
            return original_open(path, mode, **kwargs)

        with patch.object(Path, "open", racing_open), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("--demo")
        self.assertEqual(list(self.out.iterdir()), [first])
        self.assertEqual(first.read_bytes(), b"another writer")

    def test_existing_file_stops_all_writes(self):
        self.out.mkdir()
        target = self.out / "demo_year_20261212_en.svg"
        target.write_text("keep this", encoding="utf-8")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("--demo")
        self.assertEqual(list(self.out.iterdir()), [target])
        self.assertEqual(target.read_text(encoding="utf-8"), "keep this")

    def test_codex_local_midnight_leap_day_and_exclusive_end(self):
        # Use local timestamps so the same boundary test works in multiple time zones.
        path = self.make_db(
            [
                int(datetime.fromisoformat(stamp).timestamp())
                for stamp in (
                    "2023-12-31T23:59:59",
                    "2024-01-01T00:00:00",
                    "2024-01-01T23:59:59",
                    "2024-02-29T15:00:00",
                    "2024-03-01T00:00:00",
                    "2025-01-01T00:00:00",
                )
            ]
        )
        before = path.read_bytes()
        through, rows = report.codex_counts(path, 2024, date(2024, 2, 29))
        self.assertEqual(through, date(2024, 2, 29))
        self.assertEqual(rows, [counts(1, 2), counts(1, 1)])
        self.run_cli("--codex-db", str(path), "--year", "2024", "--lang", "en")
        self.assertEqual(len(list(self.out.iterdir())), 2)
        for item in self.out.iterdir():
            text = item.read_text(encoding="utf-8")
            self.assertIn("2024-12-31", text)
            self.assertNotIn("SYNTHETIC-TITLE", text)
            self.assertNotIn("MESSAGE-CANARY", text)
            self.assertNotIn(str(self.directory), text)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(set(self.directory.iterdir()), {self.out, path})

    def test_codex_queries_only_creation_times(self):
        path = self.make_db([int(datetime(2024, 2, 1).timestamp())])
        connect = sqlite3.connect
        fields = set()

        def record(action, table, column, *args):
            if action == sqlite3.SQLITE_READ and table == "threads" and column:
                fields.add(column)
            return sqlite3.SQLITE_OK

        def instrument(db_url, **kwargs):
            self.assertTrue(db_url.endswith("?mode=ro&immutable=1"))
            db = connect(db_url, **kwargs)
            db.set_authorizer(record)
            return db

        with patch("sqlite3.connect", side_effect=instrument):
            report.codex_counts(path, 2024, date(2024, 12, 31))
        self.assertEqual(fields, {"created_at"})

    def test_codex_special_uri_characters_and_literal_sidecar_names(self):
        folder = self.directory / "local #1?%20"
        folder.mkdir()
        stamp = int(datetime(2024, 2, 29, 12).timestamp())
        path = self.make_db([stamp], folder / "state #?%23.sqlite")
        before = path.read_bytes()
        mtime = path.stat().st_mtime_ns
        directory_mtime = folder.stat().st_mtime_ns
        self.assertEqual(report.codex_counts(path, 2024, date(2024, 2, 29))[1][-1], counts(1, 1))
        self.assertEqual(folder.stat().st_mtime_ns, directory_mtime)
        self.assertEqual(list(folder.iterdir()), [path])
        for suffix in ("-wal", "-journal"):
            with self.subTest(suffix=suffix):
                sidecar = Path(str(path) + suffix)
                sidecar.write_bytes(b"pending")
                with self.assertRaisesRegex(ValueError, "journal"):
                    report.codex_counts(path, 2024, date(2024, 2, 29))
                self.assertEqual(sidecar.read_bytes(), b"pending")
                self.assertEqual(set(folder.iterdir()), {path, sidecar})
                sidecar.unlink()
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(path.stat().st_mtime_ns, mtime)

    def test_codex_missing_created_at_is_a_validation_error_even_for_empty_threads(self):
        path = self.directory / "missing-column.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE threads(id INTEGER)")
        with self.assertRaisesRegex(ValueError, r"threads\.created_at"):
            report.codex_counts(path, 2024, date(2024, 12, 31))

    def test_codex_missing_data_does_not_fall_back_to_demo_or_other_years(self):
        path = self.make_db([int(datetime(2023, 12, 31).timestamp())])
        with self.assertRaises(ValueError):
            report.codex_counts(path, 2024, date(2024, 12, 31))
        with self.assertRaises(ValueError):
            report.codex_counts(path, 2025, date(2024, 12, 31))

    def test_codex_rejects_milliseconds_and_open_journal(self):
        path = self.make_db([1709515500000])
        with self.assertRaisesRegex(ValueError, "Unix seconds"):
            report.codex_counts(path, 2024, date(2024, 12, 31))
        journal = Path(str(path) + "-wal")
        journal.write_bytes(b"leave intact")
        with self.assertRaisesRegex(ValueError, "journal"):
            report.codex_counts(path, 2024, date(2024, 12, 31))
        self.assertEqual(journal.read_bytes(), b"leave intact")

    def test_codex_rejects_nonempty_wal_and_journal_sidecars_independently(self):
        times = [
            int(datetime(2024, 1, 15, 9, 0, 0).timestamp()),
            int(datetime(2024, 2, 20, 14, 30, 0).timestamp()),
        ]
        for suffix in ("-wal", "-journal"):
            with self.subTest(sidecar=suffix):
                case_dir = self.directory / f"nonempty_{suffix.lstrip('-')}"
                case_dir.mkdir()
                path = self.make_db(times, name=f"{case_dir.name}/synthetic.sqlite")
                db_before = path.read_bytes()
                sidecar = Path(str(path) + suffix)
                sidecar.write_bytes(b"pending")
                with self.assertRaisesRegex(ValueError, "journal"):
                    report.codex_counts(path, 2024, date(2024, 12, 31))
                self.assertEqual(path.read_bytes(), db_before)
                self.assertEqual(sidecar.read_bytes(), b"pending")
                self.assertEqual(set(case_dir.iterdir()), {path, sidecar})

    def test_codex_allows_empty_sidecars_without_changing_counts_or_inputs(self):
        times = [
            int(datetime(2024, 1, 15, 9, 0, 0).timestamp()),
            int(datetime(2024, 1, 15, 18, 0, 0).timestamp()),
            int(datetime(2024, 2, 20, 14, 30, 0).timestamp()),
        ]
        baseline_dir = self.directory / "baseline_no_sidecar"
        baseline_dir.mkdir()
        baseline_path = self.make_db(times, name=f"{baseline_dir.name}/synthetic.sqlite")
        expected = report.codex_counts(baseline_path, 2024, date(2024, 2, 29))
        self.assertEqual(expected, (date(2024, 2, 29), [counts(1, 2), counts(1, 1)]))

        for label, suffixes in (
            ("empty_wal", ("-wal",)),
            ("empty_journal", ("-journal",)),
            ("empty_both", ("-wal", "-journal")),
        ):
            with self.subTest(case=label):
                case_dir = self.directory / label
                case_dir.mkdir()
                path = self.make_db(times, name=f"{label}/synthetic.sqlite")
                db_before = path.read_bytes()
                sidecars = []
                for suffix in suffixes:
                    sidecar = Path(str(path) + suffix)
                    sidecar.write_bytes(b"")
                    sidecars.append(sidecar)
                result = report.codex_counts(path, 2024, date(2024, 2, 29))
                self.assertEqual(result, expected)
                self.assertEqual(path.read_bytes(), db_before)
                for sidecar in sidecars:
                    self.assertEqual(sidecar.read_bytes(), b"")
                self.assertEqual(set(case_dir.iterdir()), {path, *sidecars})

    def test_package_docs_and_links(self):
        manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], marketplace["plugins"][0]["name"])
        for path in [*ROOT.glob("README*.md"), *SAMPLES.glob("README*.md")]:
            content = path.read_text(encoding="utf-8")
            if path.parent == ROOT:
                self.assertIn("main-v" + manifest["version"], content)
            for href in re.findall(r'(?:\]\(|href="|src=")([^)" ]+)', content):
                if href.startswith(("http:", "https:", "#")):
                    continue
                self.assertTrue((path.parent / href.split("#")[0]).exists(), (path.name, href))

    def test_manual_monthly_input_cli_missing_months_and_tied_peaks(self):
        source = self.directory / "months.json"
        source.write_text(
            monthly(
                {
                    "01": counts(3, 5, 2),
                    "03": counts(3, 4, None),
                },
                "2025-04-15",
            ),
            encoding="utf-8",
        )
        self.run_cli("--input", str(source))
        files = sorted(path.name for path in self.out.iterdir())
        self.assertEqual(
            files,
            [
                "year_20250415_en.md",
                "year_20250415_en.svg",
                "year_20250415_zh.md",
                "year_20250415_zh.svg",
            ],
        )
        en_md = (self.out / "year_20250415_en.md").read_text(encoding="utf-8")
        self.assertIn("2025-01-01 — 2025-04-15 · inclusive", en_md)
        self.assertIn("| Active days | 6 | 2/4 |", en_md)
        self.assertIn("| New sessions | 9 | 2/4 |", en_md)
        self.assertIn("| Local commits | 2 | 1/4 |", en_md)
        self.assertIn("| 2025-02 | — | — | — |", en_md)
        self.assertIn("| 2025-04 | — | — | — |", en_md)
        self.assertIn("month 01, 03", en_md)

        en_svg = (self.out / "year_20250415_en.svg").read_text(encoding="utf-8")
        svg = ElementTree.fromstring(en_svg)
        self.assertEqual(svg.attrib["viewBox"], "0 0 1080 1920")
        self.assertNotIn("Highest recorded month", en_svg)
        lime_blocks = [
            node for node in svg.iter() if node.get("width") == "60" and node.get("fill") == "#D4FD72"
        ]
        self.assertEqual(len(lime_blocks), 6)

    def test_singular_english_counts_and_codex_zero_guard(self):
        through, rows = report.parse(monthly({"01": counts(1, 1, 1)}, "2025-01-10"))
        en_md = report.markdown(through, rows, False, False)
        self.assertIn("1 active day (month 01)", en_md)
        self.assertIn("Across 1 month with both measures, 1 new session over 1 active day", en_md)
        en_svg = report.poster(through, rows, False, False)
        self.assertIn("1 recorded active day across 1 month.", en_svg)
        self.assertIn("Active-day coverage   1 / 1 month", en_svg)
        self.assertIn("1 / 1 month recorded", en_svg)

        zero_through, zero_rows = report.parse(monthly({"01": counts(0, 0, None)}, "2025-01-10"))
        codex_svg = report.poster(zero_through, zero_rows, False, False, codex=True)
        ElementTree.fromstring(codex_svg)
        self.assertIn(">—</text>", codex_svg)

    def test_codex_timezone_boundaries_across_utc_offsets(self):
        # 2024-12-31T20:00:00Z is 2024-12-31 in UTC / Los Angeles, and 2025-01-01 in Shanghai.
        ts = 1735675200
        path = self.make_db([ts])
        script = SCRIPTS / "year_report.py"

        for tz, year, expected_month, expected_range in (
            ("UTC", "2024", "| 2024-12 | 1 | 1 | — |", "2024-01-01 — 2024-12-31"),
            ("America/Los_Angeles", "2024", "| 2024-12 | 1 | 1 | — |", "2024-01-01 — 2024-12-31"),
            ("Asia/Shanghai", "2025", "| 2025-01 | 1 | 1 | — |", "2025-01-01 — 2025-12-31"),
        ):
            out = self.directory / f"tz_{year}_{tz.replace('/', '_')}"
            env = dict(os.environ, TZ=tz)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--codex-db",
                    str(path),
                    "--year",
                    year,
                    "--lang",
                    "en",
                    "--no-poster",
                    "--out",
                    str(out),
                ],
                env=env,
                capture_output=True,
                encoding="utf-8",
                check=True,
            )
            self.assertIn(str(out), proc.stdout)
            md_files = list(out.glob("codex_year_*.md"))
            self.assertEqual(len(md_files), 1)
            text = md_files[0].read_text(encoding="utf-8")
            self.assertIn(expected_range, text)
            self.assertIn(expected_month, text)

        # Under Asia/Shanghai, 2024 has no threads because ts rolled into 2025-01-01.
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--codex-db",
                str(path),
                "--year",
                "2024",
                "--out",
                str(self.directory / "tz_shanghai_2024"),
            ],
            env=dict(os.environ, TZ="Asia/Shanghai"),
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("no dated Codex threads", proc.stderr)

    def test_codex_partial_year_excludes_future_timestamps_and_rejects_empty_or_invalid(self):
        # Today = 2024-06-15: include 2024-06-15, exclude 2024-06-16.
        path = self.make_db(
            [
                int(datetime(2024, 6, 15, 23, 59, 59).timestamp()),
                int(datetime(2024, 6, 16, 0, 0, 0).timestamp()),
            ]
        )
        through, rows = report.codex_counts(path, 2024, date(2024, 6, 15))
        self.assertEqual(through, date(2024, 6, 15))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[-1], counts(1, 1, None))

        empty_db = self.make_db([], name="empty.sqlite")
        with self.assertRaisesRegex(ValueError, "no dated Codex threads"):
            report.codex_counts(empty_db, 2024, date(2024, 6, 15))

        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("--demo", "--year", "2024")

        big_json = self.directory / "too_big.json"
        big_json.write_text("{" + (" " * 70000) + "}", encoding="utf-8")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("--input", str(big_json))

    def test_codex_rejects_incompatible_sqlite_schemas(self):
        script = SCRIPTS / "year_report.py"
        cases = (
            (
                "missing_threads_table",
                "CREATE TABLE sessions(id INTEGER, started_at INTEGER)",
                "INSERT INTO sessions VALUES (1, 1704110400)",
                "expected a threads table",
            ),
            (
                "missing_created_at_column",
                "CREATE TABLE threads(id INTEGER, title TEXT)",
                "INSERT INTO threads VALUES (1, 'SYNTHETIC-TITLE')",
                "threads.created_at",
            ),
        )
        for name, ddl, dml, expected_error in cases:
            with self.subTest(case=name):
                path = self.directory / f"{name}.sqlite"
                with closing(sqlite3.connect(path)) as db:
                    db.execute(ddl)
                    db.execute(dml)
                    db.commit()
                before = path.read_bytes()
                out = self.directory / f"out_{name}"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(script),
                        "--codex-db",
                        str(path),
                        "--year",
                        "2024",
                        "--out",
                        str(out),
                    ],
                    capture_output=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(expected_error, proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertNotIn("SYNTHETIC-TITLE", proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertFalse(out.exists())
                self.assertEqual(path.read_bytes(), before)
                for suffix in ("-wal", "-shm", "-journal"):
                    self.assertFalse(Path(str(path) + suffix).exists())

    def test_svg_desc_includes_cutoff_and_headline_metrics_for_both_locales(self):
        # Demo posters: cutoff, active days/months, new sessions and local commits.
        for locale, expected in (
            (
                "en",
                (
                    "Through 2026-12-12: 192 recorded active days across 12 months. "
                    "New sessions: 546. Local commits: 352 (11 / 12 months recorded)."
                    " Active days by month. January, 8 days. February, 11 days. March, 16 days. "
                    "April, 14 days. May, 21 days. June, 17 days. July, 13 days. August, 19 days. "
                    "September, 23 days. October, 26 days. November, 18 days. December, 6 days."
                ),
            ),
            (
                "zh",
                (
                    "截至 2026-12-12：已记录 192 个活跃日，覆盖 12 个月。新会话：546。本地提交：352（有记录的月份 11 / 12）。"
                    "每月活跃天数为1月8天，2月11天，3月16天，4月14天，5月21天，6月17天，"
                    "7月13天，8月19天，9月23天，10月26天，11月18天，12月6天。"
                ),
            ),
        ):
            with self.subTest(case=f"demo_{locale}"):
                text = (SAMPLES / f"demo_year_20261212_{locale}.svg").read_text(encoding="utf-8")
                self.assertEqual(read_desc(text), expected)

        # Keep zero distinct from unavailable for both locales.
        through, zero_sessions_missing_commits = report.parse(
            monthly({"01": counts(0, 0, None)}, "2025-01-15")
        )
        en_desc = read_desc(report.poster(through, zero_sessions_missing_commits, False, False))
        self.assertIn("Through 2025-01-15:", en_desc)
        self.assertIn("New sessions: 0.", en_desc)
        self.assertIn("Local commits: unavailable.", en_desc)
        zh_desc = read_desc(report.poster(through, zero_sessions_missing_commits, True, False))
        self.assertIn("截至 2025-01-15：", zh_desc)
        self.assertIn("新会话：0。", zh_desc)
        self.assertIn("本地提交：无记录。", zh_desc)

        through, missing_sessions_zero_commits = report.parse(
            monthly({"01": counts(2, None, 0)}, "2025-01-15")
        )
        en_desc2 = read_desc(report.poster(through, missing_sessions_zero_commits, False, False))
        self.assertIn("New sessions: unavailable.", en_desc2)
        self.assertIn("Local commits: 0.", en_desc2)
        zh_desc2 = read_desc(report.poster(through, missing_sessions_zero_commits, True, False))
        self.assertIn("新会话：无记录。", zh_desc2)
        self.assertIn("本地提交：0。", zh_desc2)

        # Codex mode describes starts per active day instead of local commits.
        through, codex_rows = report.parse(monthly({"01": counts(2, 5, None)}, "2025-02-10"))
        en_codex = read_desc(report.poster(through, codex_rows, False, False, codex=True))
        self.assertIn("Through 2025-02-10:", en_codex)
        self.assertIn("New sessions: 5 (1 / 2 months recorded).", en_codex)
        self.assertIn("Starts per active day: 2.50.", en_codex)
        self.assertNotIn("Local commits", en_codex)

        zh_codex = read_desc(report.poster(through, codex_rows, True, False, codex=True))
        self.assertIn("截至 2025-02-10：", zh_codex)
        self.assertIn("新会话：5（有记录的月份 1 / 2）。", zh_codex)
        self.assertIn("每活跃日会话数：2.50。", zh_codex)
        self.assertNotIn("本地提交", zh_codex)

        # Codex zero active days: ratio is unavailable while sessions stays 0.
        en_codex_zero = read_desc(
            report.poster(through, zero_sessions_missing_commits, False, False, codex=True)
        )
        self.assertIn("New sessions: 0.", en_codex_zero)
        self.assertIn("Starts per active day: unavailable.", en_codex_zero)
        zh_codex_zero = read_desc(
            report.poster(through, zero_sessions_missing_commits, True, False, codex=True)
        )
        self.assertIn("新会话：0。", zh_codex_zero)
        self.assertIn("每活跃日会话数：无记录。", zh_codex_zero)

    def test_svg_desc_distinguishes_monthly_patterns_with_the_same_totals(self):
        through, first = report.parse(monthly({"01": counts(2, 2), "02": counts(0, 0)}, "2024-03-12"))
        _, second = report.parse(monthly({"01": counts(0, 0), "02": counts(2, 2)}, "2024-03-12"))
        for zh, early, late in (
            (False, "January, 2 days. February, 0 days. March, unavailable.",
             "January, 0 days. February, 2 days. March, unavailable."),
            (True, "1月2天，2月0天，3月无记录。", "1月0天，2月2天，3月无记录。"),
        ):
            with self.subTest(zh=zh):
                descriptions = []
                for rows in (first, second):
                    root = ElementTree.fromstring(report.poster(through, rows, zh, False))
                    descriptions.append(root.findtext("{http://www.w3.org/2000/svg}desc") or "")
                self.assertTrue(descriptions[0].endswith(early), descriptions[0])
                self.assertTrue(descriptions[1].endswith(late), descriptions[1])
                for text in descriptions:
                    self.assertNotIn("4月" if zh else "April", text)

    def test_svg_desc_reports_partial_session_and_commit_coverage_independently(self):
        # Identical headline totals (active=4, sessions=5, commits=2), different coverage.
        through, full_rows = report.parse(monthly({"01": counts(3, 3, 2), "02": counts(1, 2, 0)}))
        _, partial_both = report.parse(monthly({"01": counts(3, 5, 2), "02": counts(1, None, None)}))
        _, partial_sessions = report.parse(monthly({"01": counts(3, 5, 2), "02": counts(1, None, 0)}))
        _, partial_commits = report.parse(monthly({"01": counts(3, 3, 2), "02": counts(1, 2, None)}))

        en_full = read_desc(report.poster(through, full_rows, False, False))
        en_both = read_desc(report.poster(through, partial_both, False, False))
        en_sessions = read_desc(report.poster(through, partial_sessions, False, False))
        en_commits = read_desc(report.poster(through, partial_commits, False, False))

        self.assertNotEqual(en_full, en_both)
        self.assertIn("New sessions: 5. Local commits: 2.", en_full)
        self.assertIn(
            "New sessions: 5 (1 / 2 months recorded). Local commits: 2 (1 / 2 months recorded).",
            en_both,
        )
        self.assertIn("New sessions: 5 (1 / 2 months recorded). Local commits: 2.", en_sessions)
        self.assertIn("New sessions: 5. Local commits: 2 (1 / 2 months recorded).", en_commits)

        zh_full = read_desc(report.poster(through, full_rows, True, False))
        zh_both = read_desc(report.poster(through, partial_both, True, False))
        zh_sessions = read_desc(report.poster(through, partial_sessions, True, False))
        zh_commits = read_desc(report.poster(through, partial_commits, True, False))

        self.assertNotEqual(zh_full, zh_both)
        self.assertIn("新会话：5。本地提交：2。", zh_full)
        self.assertIn("新会话：5（有记录的月份 1 / 2）。本地提交：2（有记录的月份 1 / 2）。", zh_both)
        self.assertIn("新会话：5（有记录的月份 1 / 2）。本地提交：2。", zh_sessions)
        self.assertIn("新会话：5。本地提交：2（有记录的月份 1 / 2）。", zh_commits)

        # Codex mode reports partial session coverage without adding commit text.
        en_codex_partial = read_desc(report.poster(through, partial_both, False, False, codex=True))
        zh_codex_partial = read_desc(report.poster(through, partial_both, True, False, codex=True))
        self.assertIn("New sessions: 5 (1 / 2 months recorded).", en_codex_partial)
        self.assertIn("Starts per active day: 1.25.", en_codex_partial)
        self.assertNotIn("Local commits", en_codex_partial)
        self.assertIn("新会话：5（有记录的月份 1 / 2）。", zh_codex_partial)
        self.assertIn("每活跃日会话数：1.25。", zh_codex_partial)
        self.assertNotIn("本地提交", zh_codex_partial)

        # Unavailable stays distinct from partial zero coverage.
        _, partial_zero_missing = report.parse(monthly({"01": counts(0, 0, None), "02": counts(1, None, None)}))
        en_zero = read_desc(report.poster(through, partial_zero_missing, False, False))
        zh_zero = read_desc(report.poster(through, partial_zero_missing, True, False))
        self.assertIn("New sessions: 0 (1 / 2 months recorded). Local commits: unavailable.", en_zero)
        self.assertIn("新会话：0（有记录的月份 1 / 2）。本地提交：无记录。", zh_zero)

    def test_monthly_json_input_size_boundary(self):
        script = SCRIPTS / "year_report.py"
        payload = monthly({"01": counts(3, 5, 2), "02": counts(4, 6, 1)}, "2024-02-29")
        base_bytes = payload.encode("utf-8")
        self.assertLess(len(base_bytes), 65536)

        exact_limit = self.directory / "exact_64kib.json"
        exact_limit.write_bytes(base_bytes + (b" " * (65536 - len(base_bytes))))
        self.assertEqual(exact_limit.stat().st_size, 65536)

        over_limit = self.directory / "over_64kib.json"
        over_limit.write_bytes(base_bytes + (b" " * (65537 - len(base_bytes))))
        self.assertEqual(over_limit.stat().st_size, 65537)

        ok_out = self.directory / "out_exact"
        ok_proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--input",
                str(exact_limit),
                "--lang",
                "en",
                "--no-poster",
                "--out",
                str(ok_out),
            ],
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)
        md_path = ok_out / "year_20240229_en.md"
        self.assertEqual(sorted(p.name for p in ok_out.iterdir()), ["year_20240229_en.md"])
        md_text = md_path.read_text(encoding="utf-8")
        self.assertIn("| 2024-01 | 3 | 5 | 2 |", md_text)
        self.assertIn("| 2024-02 | 4 | 6 | 1 |", md_text)

        fail_out = self.directory / "out_over"
        fail_proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--input",
                str(over_limit),
                "--lang",
                "en",
                "--no-poster",
                "--out",
                str(fail_out),
            ],
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertNotEqual(fail_proc.returncode, 0)
        self.assertIn("expected a local JSON file up to 64 KiB", fail_proc.stderr)
        self.assertFalse(fail_out.exists())


if __name__ == "__main__":
    unittest.main()

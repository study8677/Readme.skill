"""Run the Claude and Codex history snippets with only synthetic data."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"
MAY = {"WINDOW_REQUESTED": "1", "REPORT_START": "2026-05-01", "REPORT_END_EXCL": "2026-06-01"}


class ClaudeHistoryTests(unittest.TestCase):
    snippet: str
    codex_snippet: str

    @classmethod
    def setUpClass(cls):
        skill = SKILL.read_text(encoding="utf-8")
        section = skill.split("### 2.2 ", 1)[1].split("### 2.3 ", 1)[0]
        cls.snippet, = re.findall(r"```bash\n(.*?)\n```", section, re.DOTALL)
        codex = skill.split("### 3.2 ", 1)[1].split("### 3.3 ", 1)[0]
        invocation, = re.findall(r"```bash\n(.*?)\n```", codex, re.DOTALL)
        cls.codex_snippet = cls.snippet.rsplit("\nreadme_history claude", 1)[0] + "\n" + invocation

    def query(self, entries, tz="UTC", source="claude", **window):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / f".{source}/history.jsonl"
            path.parent.mkdir()
            with path.open("wb") as stream:
                for entry in entries:
                    line = entry if isinstance(entry, bytes) else json.dumps(entry).encode("utf-8")
                    stream.write(line + b"\n")
            snippet = self.codex_snippet if source == "codex" else self.snippet
            result = subprocess.run(
                ["bash", "-eu"], input='python3() { "$PYTHON" "$@"; }\n' + snippet,
                env={"PATH": os.environ["PATH"], "PYTHON": sys.executable, "HOME": home, "TZ": tz, **window},
                capture_output=True, encoding="utf-8", check=True,
            )
            self.assertEqual(result.stderr, "")
            return [line.strip() for line in result.stdout.splitlines()]

    def test_epoch_and_utc_iso_follow_local_midnight(self):
        for tz, inside, outside in (
            ("Asia/Shanghai", "2026-04-30T16:30:00", "2026-05-31T16:30:00"),
            ("America/New_York", "2026-06-01T03:30:00", "2026-05-01T03:30:00"),
        ):
            with self.subTest(tz=tz):
                entries = []
                for stamp, command in ((inside, "/plan"), (outside, "/clear")):
                    seconds = int(datetime.fromisoformat(stamp + "+00:00").timestamp())
                    for value in (seconds * 1000, seconds, str(seconds), str(seconds * 1000),
                                  seconds + 0.5, seconds * 1000 + 0.5, stamp + "Z"):
                        entries.append({"display": command + " arguments", "timestamp": value})
                self.assertEqual(self.query(entries, tz, **MAY), ["7 /plan", "total=7 cmd=7 plain=0"])

    def test_iso_fractions_and_timezones(self):
        entries = [{"display": "/ok", "timestamp": "2026-05-05T12:00:00" + suffix}
                   for suffix in (".5Z", ".12Z", ".1234Z", ".123456789Z", "z", "+0800", "+00")]
        entries.extend({"display": "/skip", "timestamp": value} for value in (
            "2026-05-01T01:00:00+0800", "2026-05-05Z", "2026-05-05T12:00:00.5",
        ))
        self.assertEqual(self.query(entries, **MAY), ["7 /ok", "total=7 cmd=7 plain=0"])

    def test_bom_and_bare_slashes(self):
        entries = [b'\xef\xbb\xbf{"display":"/first arg"}', {"display": "/"}, {"display": "/ hello"}]
        self.assertEqual(self.query(entries), ["1 /first", "total=3 cmd=1 plain=2"])

    def test_paths_and_malformed_commands_are_not_printed(self):
        entries = [{"display": value} for value in ("/Users/PRIVATE/file", "/\ud800", "/ok:yes a")]
        self.assertEqual(self.query(entries), ["1 /ok:yes", "total=3 cmd=1 plain=2"])

    @unittest.skipUnless(shutil.which("jq"), "Claude project lookup requires jq")
    def test_project_lookup_handles_multiple_sessions_and_non_message_rows(self):
        section = SKILL.read_text(encoding="utf-8").split("### 2.3 ", 1)[1].split("### 2.4 ", 1)[0]
        snippet, = [block for block in re.findall(r"```bash\n(.*?)\n```", section, re.DOTALL)
                    if "<encoded>" in block]
        with tempfile.TemporaryDirectory() as home:
            project = Path(home) / ".claude/projects/synthetic project"
            project.mkdir(parents=True)
            (project / "first.jsonl").write_bytes(b'{}\n{"cwd":null}\n')
            (project / "second.jsonl").write_bytes(
                b'{broken\n{"cwd":""}\n{"cwd":"/work/my repo"}\n{"cwd":"/work/other"}\n'
            )
            result = subprocess.run(
                ["bash", "-eu", "-c", snippet.replace("<encoded>", project.name)],
                env={"PATH": os.environ["PATH"], "HOME": home},
                capture_output=True, encoding="utf-8", check=True,
            )
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout, "/work/my repo\n")

    def test_codex_history_filters_before_counting_sessions_and_sampling(self):
        start = int(datetime.fromisoformat("2026-05-01T00:00:00+08:00").timestamp())
        end = int(datetime.fromisoformat("2026-06-01T00:00:00+08:00").timestamp())
        entries = [
            {"ts": start - 1, "session_id": "past", "text": "outside\n" * 310},
            {"ts": start, "session_id": "a", "text": "first"},
            {"ts": (end - 1) * 1000, "session_id": "a", "text": "last"},
            {"ts": "2026-04-30T16:00:00Z", "session_id": "b", "text": "May"},
            {"ts": end, "session_id": "next", "text": "outside"},
            {"text": "undated"}, b"{broken",
        ]
        self.assertEqual(self.query(entries, "Asia/Shanghai", source="codex", **MAY),
                         ["total=3 sessions=2", "first", "last", "May"])
        self.assertEqual(self.query(entries, source="codex"), ["total=6 sessions=4"] + ["outside"] * 300)

    def test_inclusive_start_and_exclusive_end(self):
        entries = [
            {"timestamp": "2026-05-01T03:59:59.999Z", "display": "/before"},
            {"timestamp": "2026-05-01T00:00:00-04:00", "display": "/start"},
            {"timestamp": "2026-06-01T03:59:59.999Z", "display": "plain"},
            {"timestamp": "2026-06-01T04:00:00Z", "display": "/end"},
        ]
        self.assertEqual(self.query(entries, "America/New_York", **MAY), ["1 /start", "total=2 cmd=1 plain=1"])

    def test_bad_lines_undated_entries_and_non_string_displays(self):
        entries: list[object] = [b"{broken", b"\xff", b"", [], None, 23, "text", {"display": "/missing"}]
        invalid: tuple[object, ...] = (
            None, True, "2026-05-01T12:00:00", "2026-05-01", "invalid", {}, float("nan"), float("inf"),
        )
        entries.extend({"timestamp": value, "display": "/bad"} for value in invalid)
        entries.extend({"timestamp": "2026-05-02T00:00:00Z", "display": value}
                       for value in (None, 123, ["/bad"], "/ok arg"))
        self.assertEqual(self.query(entries, **MAY), ["1 /ok", "total=4 cmd=1 plain=3"])
        self.assertEqual(self.query(entries), ["8 /bad", "1 /ok", "1 /missing", "total=13 cmd=10 plain=3"])

    def test_default_counts_all_prompts_but_only_lists_top_fifteen(self):
        entries = [{"display": f"/cmd{i} argument"} for i in range(1, 17) for _ in range(i)]
        entries.extend([{"display": "ordinary prompt"}, {"display": " /not-a-command"}])
        expected = [f"{i} /cmd{i}" for i in range(16, 1, -1)]
        self.assertEqual(self.query(entries), expected + ["total=138 cmd=136 plain=2"])
        self.assertEqual(self.query(entries, **MAY), ["total=0 cmd=0 plain=0"])

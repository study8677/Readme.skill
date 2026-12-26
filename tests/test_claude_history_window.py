"""Run Step 2.2 with a temporary HOME containing only synthetic Claude history."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"
MAY = {"WINDOW_REQUESTED": "1", "REPORT_START": "2026-05-01", "REPORT_END_EXCL": "2026-06-01"}


class ClaudeHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        section = SKILL.read_text(encoding="utf-8").split("### 2.2 ", 1)[1].split("### 2.3 ", 1)[0]
        cls.snippet, = re.findall(r"```bash\n(.*?)\n```", section, re.S)

    def query(self, entries, tz="UTC", **window):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / ".claude/history.jsonl"
            path.parent.mkdir()
            with path.open("wb") as stream:
                for entry in entries:
                    line = entry if isinstance(entry, bytes) else json.dumps(entry).encode("utf-8")
                    stream.write(line + b"\n")
            result = subprocess.run(
                ["bash", "-eu", "-c", 'python3() { "$PYTHON" "$@"; }\n' + self.snippet],
                env={"PATH": os.environ["PATH"], "PYTHON": sys.executable, "HOME": home, "TZ": tz, **window},
                capture_output=True, text=True, check=True,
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

    def test_inclusive_start_and_exclusive_end(self):
        entries = [
            {"timestamp": "2026-05-01T03:59:59.999Z", "display": "/before"},
            {"timestamp": "2026-05-01T00:00:00-04:00", "display": "/start"},
            {"timestamp": "2026-06-01T03:59:59.999Z", "display": "plain"},
            {"timestamp": "2026-06-01T04:00:00Z", "display": "/end"},
        ]
        self.assertEqual(self.query(entries, "America/New_York", **MAY), ["1 /start", "total=2 cmd=1 plain=1"])

    def test_bad_lines_undated_entries_and_non_string_displays(self):
        entries = [b"{broken", b"\xff", b"", [], None, 23, "text", {"display": "/missing"}]
        entries.extend({"timestamp": value, "display": "/bad"} for value in (
            None, True, "2026-05-01T12:00:00", "2026-05-01", "invalid", {}, float("nan"), float("inf"),
        ))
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

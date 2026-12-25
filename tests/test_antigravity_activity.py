"""Exercise the documented Antigravity aggregation with synthetic metadata."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AntigravityActivityTests(unittest.TestCase):
    def query(self, metadata, start="", end=""):
        skill = (ROOT / "skills/readme-skill/SKILL.md").read_text(encoding="utf-8")
        section = skill.split("## Step 3d —", 1)[1].split("## Step 3e —", 1)[0]
        uuid_pattern = re.search(r"^AG_UUID_RE='([^']+)'$", section, re.M).group(1)
        activity = section.split("# Activity by local day and month", 1)[1]
        script = re.search(r"<<'PY'\n(.*?)\nPY\n", activity, re.S).group(1)
        with tempfile.TemporaryDirectory() as temporary:
            brain = Path(temporary)
            task = brain / "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            task.mkdir()
            for index, payload in enumerate(metadata):
                (task / f"artifact-{index}.metadata.json").write_text(payload, encoding="utf-8")
            unrelated = brain / "tempmediaStorage"
            unrelated.mkdir()
            (unrelated / "ignored.metadata.json").write_text(metadata[0], encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-c", script, str(brain), uuid_pattern,
                 "1" if start else "0", start, end],
                env=dict(os.environ, TZ="PST8PDT"),
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

    def test_local_midnight_changes_day_month_and_window(self):
        metadata = [json.dumps({"updatedAt": stamp}) for stamp in (
            "2026-03-01T07:30:00Z",
            "2026-03-01T08:00:00Z",
            "2026-04-01T00:00:00-07:00",
        )]
        self.assertEqual(self.query(metadata), [
            "By day", "1 2026-02-28", "1 2026-03-01", "1 2026-04-01",
            "By month", "1 2026-02", "1 2026-03", "1 2026-04",
        ])
        self.assertEqual(self.query(metadata, "2026-03-01", "2026-04-01"), [
            "By day", "1 2026-03-01", "By month", "1 2026-03",
        ])

    def test_skips_unusable_timestamps(self):
        metadata = [
            '{"updatedAt":"2026-03-01T08:00:00Z"}',
            '{"updatedAt":"2026-03-01T25:00:00Z"}',
            '{"updatedAt":"2026-03-01T08:00:00"}',
            '{"updatedAt":17}',
            '{}',
            '{broken',
        ]
        self.assertEqual(self.query(metadata), [
            "By day", "1 2026-03-01", "By month", "1 2026-03",
        ])

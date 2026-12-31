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
    def query(self, metadata, start="", end="", *, artifacts=None):
        skill = (ROOT / "skills/readme-skill/SKILL.md").read_text(encoding="utf-8")
        section = skill.split("## Step 3d —", 1)[1].split("## Step 3e —", 1)[0]
        uuid_pattern, = re.findall(r"^AG_UUID_RE='([^']+)'$", section, re.MULTILINE)
        activity = section.split("# Activity by local day and month", 1)[1]
        script, = re.findall(r"<<'PY'\n(.*?)\nPY\n", activity, re.DOTALL)
        with tempfile.TemporaryDirectory(prefix="test user's brain ") as temporary:
            brain = Path(temporary)
            task = brain / "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            task.mkdir()
            for index, payload in enumerate(metadata):
                (task / f"artifact-{index}.metadata.json").write_text(payload, encoding="utf-8")
            unrelated = brain / "tempmediaStorage"
            unrelated.mkdir()
            (unrelated / "ignored.metadata.json").write_text(metadata[0], encoding="utf-8")
            if artifacts is not None:
                for name, (content, mtime) in artifacts.items():
                    path = task / name
                    path.write_bytes(content)
                    os.utime(path, (mtime, mtime))
                (task / "implementation_plan.md").symlink_to(unrelated / "ignored.metadata.json")
            output = subprocess.run(
                [sys.executable, "-c", script, str(brain), uuid_pattern,
                 "1" if start else "0", start, end],
                env=dict(os.environ, TZ="America/Los_Angeles", PYTHONIOENCODING="utf-8"),
                capture_output=True,
                encoding="utf-8",
                check=True,
            ).stdout.splitlines()
            return output[:output.index("By type")] if artifacts is None else output

    def test_window_and_exact_text_suffixes_apply_to_all_artifacts(self):
        metadata = [json.dumps({"updatedAt": "2026-03-01T08:00:00.123456789Z",
                                "artifactType": "plan", "summary": "included"}),
                    json.dumps({"updatedAt": "2026-03-01T07:59:59Z", "summary": "OUTSIDE"})]
        midnight = 1772352000  # 2026-03-01T08:00:00Z
        artifacts = {
            "task.md": (b"# Day\n- [x] ok\n", midnight),
            "walkthrough.md.resolved.12": (b"## Done\n", midnight),
            "task.md.resolved": (b"# OLD\n", midnight - 1),
            "task.md.resolved.png": (b"# IMAGE\n", midnight),
            "task.md.resolved.1.bak": (b"# BACKUP\n", midnight),
        }
        output = self.query(metadata, "2026-03-01", "2026-04-01", artifacts=artifacts)
        self.assertEqual(output[:7], ["By day", "1 2026-03-01", "By month", "1 2026-03",
                                      "By type", "1 plan", "antigravity_tasks=1"])
        self.assertCountEqual(output[7:], [
            "antigravity_checkboxes=1", "antigravity_text_files=2", "antigravity_text_lines=3",
            "antigravity_text_chars=23", "antigravity_estimated_token_equivalent=6",
            "included", "# Day", "## Done",
        ])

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

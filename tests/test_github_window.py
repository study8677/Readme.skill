"""Check the range passed by Step 4 to gh, without contacting GitHub."""

import os
import re
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


class GitHubWindowTests(unittest.TestCase):
    snippet: str

    @classmethod
    def setUpClass(cls):
        skill = Path(__file__).resolve().parents[1] / "skills/readme-skill/SKILL.md"
        step = skill.read_text(encoding="utf-8").split("## Step 4 —", 1)[1].split("## Step 5 —", 1)[0]
        cls.snippet, = (
            block for block in re.findall(r"```bash\n(.*?)\n```", step, re.DOTALL)
            if "contributionsCollection(" in block
        )

    def query_bounds(self, tz, **window):
        # Capture the real GraphQL argument vector, not a copy of the date calculation.
        result = subprocess.run(
            ["bash", "-eu", "-c", 'python3() { "$PYTHON" "$@"; }\n' + "gh() { printf '%s\\0' \"$@\"; }\n" + self.snippet],
            env={"PATH": os.environ["PATH"], "PYTHON": sys.executable, "TZ": tz, **window},
            check=True, capture_output=True, encoding="utf-8",
        )
        args = result.stdout.split("\0")[:-1]
        self.assertEqual(args[:2], ["api", "graphql"])
        fields = [args[i + 1] for i, arg in enumerate(args) if arg == "-F"]
        self.assertEqual(len(fields), 2)
        return dict(field.split("=", 1) for field in fields)

    def test_windowed_local_days(self):
        cases = (
            ("UTC", "2024-12-31", "2025-01-01", "2024-12-31T00:00:00Z", "2024-12-31T23:59:59Z"),
            ("Asia/Shanghai", "2024-02-01", "2024-03-01", "2024-01-31T16:00:00Z", "2024-02-29T15:59:59Z"),
            ("America/New_York", "2024-03-10", "2024-03-11", "2024-03-10T05:00:00Z", "2024-03-11T03:59:59Z"),
            ("America/New_York", "2024-11-03", "2024-11-04", "2024-11-03T04:00:00Z", "2024-11-04T04:59:59Z"),
        )
        for tz, start, end, expected_from, expected_to in cases:
            with self.subTest(tz=tz, start=start):
                fields = self.query_bounds(tz, WINDOW_REQUESTED="1", REPORT_START=start, REPORT_END_EXCL=end)
                self.assertEqual(fields, {"from": expected_from, "to": expected_to})

    def test_default_window_uses_utc_midnight(self):
        for tz in ("Pacific/Kiritimati", "America/Los_Angeles"):
            with self.subTest(tz=tz):
                before = datetime.now(timezone.utc).date()
                fields = self.query_bounds(tz)
                after = datetime.now(timezone.utc).date()
                # Accommodate a run straddling UTC midnight.
                self.assertIn(fields, [
                    {"from": f"{day - timedelta(days=365)}T00:00:00Z", "to": f"{day}T00:00:00Z"}
                    for day in (before, after)
                ])


if __name__ == "__main__":
    unittest.main()

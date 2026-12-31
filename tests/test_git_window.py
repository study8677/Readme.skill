"""Exercise only the documented Git snippet against isolated synthetic history."""

import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GitWindowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.gitconfig = self.directory / "gitconfig"
        self.gitconfig.write_text("[user]\n name = Synthetic User\n email = synthetic@example.invalid\n", encoding="utf-8")
        self.env = {
            "PATH": os.environ["PATH"],
            "PYTHON": sys.executable,
            "HOME": str(self.directory),
            "XDG_CONFIG_HOME": str(self.directory),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.gitconfig),
            "TZ": "UTC",
        }
        self.repo = self.directory / "synthetic repo"
        self.git("init", "--quiet", str(self.repo))
        section = (ROOT / "skills/readme-skill/SKILL.md").read_text(encoding="utf-8").split(
            "## Step 5 —", 1
        )[1].split("## Step 6", 1)[0]
        snippet, = re.findall(r"```bash\n(.*?)\n```", section, re.DOTALL)
        self.template = 'python3() { "$PYTHON" "$@"; }\n' + snippet
        # Supply one synthetic candidate directly; never run discovery or read user logs.
        self.snippet = self.template.replace("<candidate-paths>", shlex.quote(str(self.repo)))

    def git(self, *args, **env):
        return subprocess.run(
            ["git", *args], env=dict(self.env, **env), capture_output=True, encoding="utf-8", check=True
        ).stdout.strip()

    def commit(self, stamp, author=None, committer_stamp=None):
        args = ["-C", str(self.repo), "commit", "--quiet", "--allow-empty", "-m", "synthetic"]
        if author is not None:
            args.extend(["--author", author])
        self.git(*args, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=committer_stamp or stamp)
        return self.git("-C", str(self.repo), "rev-parse", "HEAD")

    def run_snippet(self, start=None, end=None):
        env = dict(self.env)
        if start is not None:
            env.update(WINDOW_REQUESTED="1", REPORT_START=start, REPORT_END_EXCL=end)
        return subprocess.run(
            ["bash", "-e", "-c", self.snippet], env=env, capture_output=True, encoding="utf-8", check=True
        ).stdout

    def query(self, start=None, end=None):
        stdout = self.run_snippet(start, end)
        return set(re.findall(r"^COMMIT\|([0-9a-f]+)\|", stdout, re.MULTILINE))

    def test_exact_boundaries_and_adjacent_windows(self):
        for tz, offset in (("UTC", "+0000"), ("Asia/Shanghai", "+0800"),
                           ("America/Los_Angeles", "-0800")):
            with self.subTest(timezone=tz):
                self.env["TZ"] = tz
                # Use distinct years so each timezone has its own boundary commits.
                year = 2024 + ("UTC", "Asia/Shanghai", "America/Los_Angeles").index(tz)
                stamps = [f"{year}-01-31 23:59:59", f"{year}-02-01 00:00:00",
                          f"{year}-02-28 23:59:59", f"{year}-03-01 00:00:00",
                          f"{year}-03-01 00:00:01", f"{year}-04-01 00:00:00"]
                hashes = [
                    self.commit(f"{stamp} {'-0700' if tz == 'America/Los_Angeles' and '-04-' in stamp else offset}")
                    for stamp in stamps
                ]
                february = self.query(f"{year}-02-01", f"{year}-03-01")
                march = self.query(f"{year}-03-01", f"{year}-04-01")
                self.assertEqual(february, set(hashes[1:3]))
                self.assertEqual(march, set(hashes[3:5]))
                self.assertFalse(february & march)

    def test_window_and_emitted_timestamp_use_committer_time(self):
        december_author = self.commit("2024-12-28 12:00:00 +0000",
                                      committer_stamp="2025-01-03 12:00:00 +0000")
        january_author = self.commit("2025-01-30 12:00:00 +0000",
                                     committer_stamp="2025-02-04 12:00:00 +0000")
        reverse_order = self.commit("2025-02-08 12:00:00 +0000",
                                    committer_stamp="2025-01-31 23:59:59 +0000")
        expected: tuple[tuple[str, str, dict[str, str]], ...] = (
            ("2024-12-01", "2025-01-01", {}),
            ("2025-01-01", "2025-02-01", {
                december_author: "2025-01-03T12:00:00+00:00",
                reverse_order: "2025-01-31T23:59:59+00:00",
            }),
            ("2025-02-01", "2025-03-01", {
                january_author: "2025-02-04T12:00:00+00:00",
            }),
        )
        for start, end, rows in expected:
            with self.subTest(start=start):
                result = self.run_snippet(start, end)
                actual = {
                    commit: stamp.replace("Z", "+00:00")
                    for commit, stamp in re.findall(r"^COMMIT\|([0-9a-f]+)\|([^\n]+)$", result, re.MULTILINE)
                }
                self.assertEqual(actual, rows)

    def test_emitted_timestamp_preserves_committer_offset(self):
        self.env["TZ"] = "Asia/Shanghai"
        commit = self.commit("2025-01-30 12:00:00 +0000",
                             committer_stamp="2025-01-31 21:30:00 +0530")
        # At exactly February 1 report-local midnight, despite the stored date.
        self.assertEqual(self.query("2025-01-01", "2025-02-01"), set())
        result = self.run_snippet("2025-02-01", "2025-03-01")
        self.assertIn(f"COMMIT|{commit}|2025-01-31T21:30:00+05:30", result.splitlines())

    def test_older_dated_descendant_does_not_hide_window_commits(self):
        if subprocess.run(["git", "-C", str(self.repo), "log", "--since-as-filter=now", "--all"],
                          env=self.env, capture_output=True, check=False).returncode:
            self.skipTest("git log --since-as-filter needs Git 2.37+")
        first = self.commit("2025-03-02 12:00:00 +0000")
        self.commit("2025-02-05 12:00:00 +0000")
        last = self.commit("2025-03-15 12:00:00 +0000")
        self.assertEqual(self.query("2025-03-01", "2025-04-01"), {first, last})

    def test_default_annual_window(self):
        now = datetime.now(timezone.utc)
        self.commit((now - timedelta(days=500)).isoformat())
        recent = self.commit((now - timedelta(days=2)).isoformat())
        self.commit((now + timedelta(days=2)).isoformat())
        self.assertEqual(self.query(), {recent})
        # Keep the existing relative annual bounds, independently of requested dates.
        self.assertIn('GIT_SINCE="1.year.ago"\n  GIT_BEFORE="now"', self.snippet)

    def test_nested_subdir_and_linked_worktree_deduplicated(self):
        now = datetime.now(timezone.utc)
        self.commit((now - timedelta(days=3)).isoformat())
        subdir = self.repo / "src"
        subdir.mkdir()

        worktree = self.directory / "linked-wt"
        self.git("-C", str(self.repo), "worktree", "add", "--quiet", "-b", "wt-branch", str(worktree))
        main_only_commit = self.commit((now - timedelta(days=2)).isoformat())
        self.git(
            "-C",
            str(worktree),
            "commit",
            "--quiet",
            "--allow-empty",
            "-m",
            "worktree commit",
            GIT_AUTHOR_DATE=(now - timedelta(days=1)).isoformat(),
            GIT_COMMITTER_DATE=(now - timedelta(days=1)).isoformat(),
        )
        wt_commit = self.git("-C", str(worktree), "rev-parse", "HEAD")

        candidates = " ".join(shlex.quote(str(p)) for p in (self.repo, subdir, worktree))
        snippet = self.template.replace("<candidate-paths>", candidates)

        result = subprocess.run(
            ["bash", "-e", "-c", snippet], env=dict(self.env), capture_output=True, encoding="utf-8", check=True
        )
        found = re.findall(r"COMMIT\|([0-9a-f]+)\|", result.stdout)
        self.assertEqual(found.count(main_only_commit), 1)
        self.assertEqual(found.count(wt_commit), 1)

    def test_shared_history_counted_once_across_worktrees(self):
        now = datetime.now(timezone.utc)

        def add(directory, name, lines, age):
            (directory / name).write_text("line\n" * lines, encoding="utf-8")
            self.git("-C", str(directory), "add", name)
            stamp = (now - timedelta(days=age)).isoformat()
            self.git("-C", str(directory), "commit", "--quiet", "-m", name,
                     GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)

        add(self.repo, "shared.txt", 3, 3)
        worktree = self.directory / "linked-wt"
        self.git("-C", str(self.repo), "worktree", "add", "--quiet", "-b", "wt-branch", str(worktree))
        add(self.repo, "main.txt", 1, 2)
        add(worktree, "branch.txt", 2, 1)
        (worktree / "shared.txt").write_text("line\n" * 2, encoding="utf-8")
        add(worktree, "shared.txt", 2, 0)
        # An unrelated clone holds the same hashes and must still be counted.
        clone = self.directory / "clone"
        self.git("clone", "--quiet", str(self.repo), str(clone))

        def totals(*paths):
            candidates = " ".join(shlex.quote(str(p)) for p in paths)
            snippet = self.template.replace("<candidate-paths>", candidates)
            out = subprocess.run(["bash", "-e", "-c", snippet], env=self.env,
                                 capture_output=True, encoding="utf-8", check=True).stdout
            rows = re.findall(r"^(\d+)\t(\d+)\t", out, re.MULTILINE)
            return (len(re.findall(r"^COMMIT\|", out, re.MULTILINE)),
                    sum(int(a) for a, _ in rows), sum(int(d) for _, d in rows))

        self.assertEqual(totals(self.repo, worktree), (4, 6, 1))
        self.assertEqual(totals(self.repo, worktree, clone), (6, 10, 1))

    def test_author_filter_matches_configured_email_literally(self):
        self.gitconfig.write_text("[user]\n name = Dev One\n email = dev.one@example.invalid\n", encoding="utf-8")
        self.commit("2025-05-31 23:59:59 +0000")
        in_window_match = self.commit("2025-06-10 12:00:00 +0000")
        self.commit("2025-06-11 12:00:00 +0000", author="Dev X <devXone@example.invalid>")
        self.commit("2025-06-12 12:00:00 +0000", author="Other <sub.dev.one@example.invalid>")
        self.assertEqual(self.query("2025-06-01", "2025-07-01"), {in_window_match})

        self.gitconfig.write_text("[user]\n name = Dev Plus\n email = dev+one@example.invalid\n", encoding="utf-8")
        plus_match = self.commit("2025-06-15 12:00:00 +0000")
        self.commit("2025-06-16 12:00:00 +0000", author="Plain <devone@example.invalid>")
        self.assertEqual(self.query("2025-06-01", "2025-07-01"), {plus_match})

    def test_valid_email_without_matching_commits_reports_zero_activity(self):
        self.commit("2025-06-10 12:00:00 +0000")
        self.gitconfig.write_text("[user]\n email = absent@example.invalid\n", encoding="utf-8")
        output = self.run_snippet("2025-06-01", "2025-07-01")
        self.assertNotIn("ATTRIBUTION_UNAVAILABLE|", output)
        self.assertNotIn("COMMIT|", output)

    def test_missing_or_unusable_email_reports_attribution_unavailable(self):
        self.commit("2025-06-10 12:00:00 +0000", author="Dev One <dev.one@example.invalid>")
        self.commit("2025-06-11 12:00:00 +0000", author="Dev X <devXone@example.invalid>")
        self.commit("2025-06-12 12:00:00 +0000", author="Dev Two <dev.two@example.invalid>")

        cases = (
            ("missing", "[user]\n name = No Email\n"),
            ("empty", "[user]\n name = Empty Email\n email = \n"),
            ("invalid", "[user]\n name = Bad Email\n email = not-an-email\n"),
            ("double-at", "[user]\n email = dev@@example.invalid\n"),
            ("multiple-at", "[user]\n email = dev@team@example.invalid\n"),
        )
        for label, cfg in cases:
            with self.subTest(config=label):
                self.gitconfig.write_text(cfg, encoding="utf-8")
                output = self.run_snippet("2025-06-01", "2025-07-01")
                self.assertIn("ATTRIBUTION_UNAVAILABLE|", output)
                self.assertEqual(re.findall(r"^COMMIT\|", output, re.MULTILINE), [])


if __name__ == "__main__":
    unittest.main()

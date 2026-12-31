"""Exercise the two local release upgrade examples inside a synthetic HOME."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("skills/readme-skill")


class InstallTests(unittest.TestCase):
    def setUp(self):
        version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        home = tempfile.TemporaryDirectory(prefix="install test ")
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.target = self.home / ".claude" / SKILL
        self.release = self.home / f"Readme.skill-{version}" / SKILL
        shutil.copytree(ROOT / SKILL, self.target, ignore=shutil.ignore_patterns("__pycache__"))
        (self.target / "SKILL.md").write_bytes(b"customized")
        examples = []
        for name in ("README.md", "README.en.md"):
            blocks = re.findall(r"```sh\n(.*?)\n```", (ROOT / name).read_text(encoding="utf-8"), re.DOTALL)
            upgrade, = [block for block in blocks if block.startswith("release_dir=")]
            rollback, = [block for block in blocks if block.startswith("rollback_aside=")]
            examples.append((upgrade, rollback))
        self.assertEqual(*examples)
        self.upgrade, self.rollback = examples[0]

    def run_example(self, script):
        return subprocess.run(
            ["sh", "-eu", "-c", script], cwd=self.home, env={"HOME": str(self.home), "PATH": os.environ["PATH"]},
            capture_output=True, encoding="utf-8", check=False,
        )

    def test_missing_or_incomplete_release_preserves_existing_copy(self):
        for missing in ("directory", "scripts/year_demo.json", "SKILL.md", "scripts/year_report.py"):
            with self.subTest(missing=missing):
                if missing != "directory":
                    shutil.copytree(self.target, self.release, dirs_exist_ok=True)
                    (self.release / missing).unlink()
                self.assertNotEqual(self.run_example(self.upgrade).returncode, 0)
                self.assertEqual((self.target / "SKILL.md").read_bytes(), b"customized")
                self.assertFalse(list(self.target.parent.parent.glob("readme-skill-backup-*")))

    def test_failed_final_move_restores_existing_copy(self):
        shutil.copytree(self.target, self.release)
        script = 'mv() { if [ "$1" = "$stage/new" ]; then return 1; fi; command mv "$@"; }\n'
        result = self.run_example(script + self.upgrade)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Upgrade failed", result.stderr)
        self.assertEqual((self.target / "SKILL.md").read_bytes(), b"customized")

    def test_failed_rollback_restores_active_installation(self):
        backup = self.home / ".claude/backup"
        shutil.copytree(self.target, backup)
        (backup / "SKILL.md").write_bytes(b"old")
        result = self.run_example(
            'target="$HOME/.claude/skills/readme-skill"\nbackup="$HOME/.claude/backup"\n'
            'mv() { if [ "$1" = "$backup" ]; then return 1; fi; command mv "$@"; }\n' + self.rollback
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Rollback failed", result.stderr)
        self.assertEqual((self.target / "SKILL.md").read_bytes(), b"customized")
        self.assertEqual((backup / "SKILL.md").read_bytes(), b"old")

    def test_installed_demo_runs_outside_repository_and_rollback_restores_edits(self):
        shutil.copytree(ROOT / SKILL, self.release, ignore=shutil.ignore_patterns("__pycache__"))
        result = self.run_example(self.upgrade)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.target / "SKILL.md").read_bytes(), (ROOT / SKILL / "SKILL.md").read_bytes())
        subprocess.run([sys.executable, self.target / "scripts/year_report.py", "--demo"],
                       cwd=self.home, capture_output=True, check=True)
        self.assertEqual(len(list((self.home / "output").iterdir())), 4)
        result = self.run_example('target="$HOME/.claude/skills/readme-skill"\n'
                                  'set -- "$HOME"/.claude/readme-skill-backup-*\nbackup=$1\n' + self.rollback)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.target / "SKILL.md").read_bytes(), b"customized")
